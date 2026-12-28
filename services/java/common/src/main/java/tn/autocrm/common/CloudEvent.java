package tn.autocrm.common;

import com.fasterxml.jackson.annotation.JsonIgnoreProperties;

/** Enveloppe CloudEvents envoyée par le sidecar Dapr aux abonnés. */
@JsonIgnoreProperties(ignoreUnknown = true)
public record CloudEvent(Event data) {}
