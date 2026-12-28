package tn.autocrm.common;

import io.micrometer.core.instrument.MeterRegistry;
import jakarta.annotation.PreDestroy;
import java.util.List;
import java.util.Set;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.stream.Collectors;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.MediaType;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;
import org.springframework.transaction.support.TransactionTemplate;
import org.springframework.web.client.RestClient;
import org.springframework.web.client.RestClientException;

/**
 * Lit la table outbox et publie chaque évènement via l'API HTTP du sidecar Dapr.
 * Un verrou PostgreSQL garantit qu'un seul pod publie à la fois, donc que l'ordre est respecté.
 */
@Component
public class OutboxRelay {

    private static final Logger log = LoggerFactory.getLogger(OutboxRelay.class);
    private static final int BATCH = 100;
    private static final long LOCK_ID = 4242;

    record Row(long id, String pubsub, String topic, String eventKey, String payload) {}

    private final JdbcClient jdbc;
    private final TransactionTemplate tx;
    private final RestClient dapr;
    private final MeterRegistry metrics;
    private final ExecutorService pool = Executors.newFixedThreadPool(8);

    OutboxRelay(JdbcClient jdbc, TransactionTemplate tx, RestClient.Builder builder,
                MeterRegistry metrics, @Value("${dapr.url}") String daprUrl) {
        this.jdbc = jdbc;
        this.tx = tx;
        this.metrics = metrics;
        this.dapr = CommonConfig.restClient(builder, daprUrl);
    }

    @Scheduled(fixedDelay = 500)
    void publishPending() {
        while (Boolean.TRUE.equals(tx.execute(status -> publishBatch()))) {
            // un lot complet a été publié : il en reste peut-être d'autres
        }
    }

    /** @return vrai s'il faut relancer immédiatement un autre lot. */
    private boolean publishBatch() {
        if (!jdbc.sql("SELECT pg_try_advisory_xact_lock(?)").param(LOCK_ID).query(Boolean.class).single()) {
            return false;
        }
        // Un quota par broker : une panne de l'un ne masque pas les évènements de l'autre.
        List<Row> rows = jdbc.sql("""
                SELECT id, pubsub, topic, event_key, payload FROM (
                    SELECT *, row_number() OVER (PARTITION BY pubsub ORDER BY id) AS rn FROM outbox_event
                ) pending WHERE rn <= ? ORDER BY id""").param(BATCH).query(Row.class).list();
        // Les évènements d'une même clé partent dans l'ordre ; les clés différentes partent en parallèle.
        Set<String> down = ConcurrentHashMap.newKeySet();
        Set<Long> published = ConcurrentHashMap.newKeySet();
        var tasks = rows.stream()
                .collect(Collectors.groupingBy(row -> row.pubsub() + row.eventKey()))
                .values().stream()
                .map(sameKey -> CompletableFuture.runAsync(() -> publishInOrder(sameKey, down, published), pool))
                .toList();
        tasks.forEach(CompletableFuture::join);
        if (!published.isEmpty()) {
            jdbc.sql("DELETE FROM outbox_event WHERE id IN (:ids)").param("ids", published).update();
        }
        return down.isEmpty() && rows.size() >= BATCH;
    }

    private void publishInOrder(List<Row> rows, Set<String> down, Set<Long> published) {
        for (Row row : rows) {
            if (down.contains(row.pubsub())) {
                return;
            }
            try {
                dapr.post()
                        .uri("/v1.0/publish/{pubsub}/{topic}?metadata.partitionKey={key}",
                                row.pubsub(), row.topic(), row.eventKey())
                        .contentType(MediaType.APPLICATION_JSON)
                        .body(row.payload())
                        .retrieve().toBodilessEntity();
                published.add(row.id());
                metrics.counter("crm.events.published", "topic", row.topic()).increment();
            } catch (RestClientException e) {
                down.add(row.pubsub());
                log.warn("Publication vers {} impossible, nouvel essai bientôt : {}", row.pubsub(), e.getMessage());
            }
        }
    }

    @PreDestroy
    void stop() {
        pool.shutdown();
    }
}
