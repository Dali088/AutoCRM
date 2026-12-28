package tn.autocrm.common;

import java.time.Instant;
import java.util.Map;
import java.util.UUID;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Component;
import org.springframework.transaction.annotation.Propagation;
import org.springframework.transaction.annotation.Transactional;
import tools.jackson.databind.json.JsonMapper;

/** Enregistre les évènements à publier dans la transaction métier en cours. */
@Component
public class Outbox {

    private final JdbcClient jdbc;
    private final JsonMapper json;

    Outbox(JdbcClient jdbc, JsonMapper json) {
        this.jdbc = jdbc;
        this.json = json;
    }

    /** Évènement métier vers Kafka. La clé garantit l'ordre des évènements d'une même entité. */
    @Transactional(propagation = Propagation.MANDATORY)
    public void event(String topic, String type, UUID key, Object payload) {
        save(Topics.EVENTS, topic, type, key, payload);
    }

    /** Demande d'envoi d'un message au client, vers RabbitMQ. */
    @Transactional(propagation = Propagation.MANDATORY)
    public void notifyCustomer(UUID customerId, String recipient, String subject, String body) {
        save(Topics.TASKS, Topics.NOTIFICATIONS, "notification.requested", customerId,
                Map.of("customerId", customerId, "recipient", recipient, "subject", subject, "body", body));
    }

    private void save(String pubsub, String topic, String type, UUID key, Object payload) {
        var event = new Event(UUID.randomUUID(), type, Instant.now(), json.valueToTree(payload));
        jdbc.sql("INSERT INTO outbox_event (pubsub, topic, event_key, payload) VALUES (?, ?, ?, ?)")
                .params(pubsub, topic, key.toString(), json.writeValueAsString(event))
                .update();
    }
}
