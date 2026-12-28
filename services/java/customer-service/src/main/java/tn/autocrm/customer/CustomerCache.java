package tn.autocrm.customer;

import io.micrometer.core.instrument.MeterRegistry;
import java.time.Duration;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.UUID;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.MediaType;
import org.springframework.stereotype.Component;
import org.springframework.web.client.RestClient;
import org.springframework.web.client.RestClientException;
import tn.autocrm.common.CommonConfig;
import tn.autocrm.customer.Model.Customer;

/**
 * Cache Redis des fiches client, à travers l'API "state" de Dapr.
 * Si Redis est arrêté, le service continue avec PostgreSQL : le cache n'est jamais obligatoire.
 * Après une erreur, le cache est ignoré pendant quelques secondes pour ne pas ralentir chaque requête.
 */
@Component
class CustomerCache {

    private static final Logger log = LoggerFactory.getLogger(CustomerCache.class);
    private static final String TTL_SECONDS = "60";
    private static final Duration TIMEOUT = Duration.ofMillis(500);
    private static final long PAUSE_NANOS = Duration.ofSeconds(10).toNanos();

    private final RestClient dapr;
    private final MeterRegistry metrics;
    private volatile long lastFailure = System.nanoTime() - PAUSE_NANOS;

    CustomerCache(RestClient.Builder builder, MeterRegistry metrics, @Value("${dapr.url}") String daprUrl) {
        this.dapr = CommonConfig.restClient(builder, daprUrl, TIMEOUT);
        this.metrics = metrics;
    }

    private boolean paused() {
        return System.nanoTime() - lastFailure < PAUSE_NANOS;
    }

    Optional<Customer> get(UUID id) {
        if (paused()) {
            return Optional.empty();
        }
        try {
            var customer = Optional.ofNullable(
                    dapr.get().uri("/v1.0/state/cache/{key}", id).retrieve().body(Customer.class));
            metrics.counter("crm.cache.requests", "result", customer.isPresent() ? "hit" : "miss").increment();
            return customer;
        } catch (RestClientException e) {
            lastFailure = System.nanoTime();
            metrics.counter("crm.cache.requests", "result", "error").increment();
            log.warn("Cache illisible : {}", e.getMessage());
            return Optional.empty();
        }
    }

    void put(Customer customer) {
        if (paused()) {
            return;
        }
        try {
            dapr.post().uri("/v1.0/state/cache").contentType(MediaType.APPLICATION_JSON)
                    .body(List.of(Map.of("key", customer.id(), "value", customer,
                            "metadata", Map.of("ttlInSeconds", TTL_SECONDS))))
                    .retrieve().toBodilessEntity();
        } catch (RestClientException e) {
            lastFailure = System.nanoTime();
            log.warn("Écriture dans le cache impossible : {}", e.getMessage());
        }
    }

    void evict(UUID id) {
        try {
            dapr.delete().uri("/v1.0/state/cache/{key}", id).retrieve().toBodilessEntity();
        } catch (RestClientException e) {
            log.warn("Invalidation du cache impossible, expiration dans {} s : {}", TTL_SECONDS, e.getMessage());
        }
    }
}
