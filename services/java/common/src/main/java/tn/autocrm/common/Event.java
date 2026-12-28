package tn.autocrm.common;

import java.time.Instant;
import java.util.UUID;
import tools.jackson.databind.JsonNode;

/** Format commun de tous les évènements métier (champ "data" du CloudEvent créé par Dapr). */
public record Event(UUID eventId, String type, Instant occurredAt, JsonNode payload) {

    public String text(String field) {
        JsonNode node = payload.get(field);
        return node == null || node.isNull() ? null : node.asString();
    }

    public UUID uuid(String field) {
        String value = text(field);
        return value == null ? null : UUID.fromString(value);
    }
}
