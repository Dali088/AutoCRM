package tn.autocrm.common;

/** Réponse de GET /dapr/subscribe : Dapr y découvre les topics à écouter. */
public record Subscription(String pubsubname, String topic, String route) {}
