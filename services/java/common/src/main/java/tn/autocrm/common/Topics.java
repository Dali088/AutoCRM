package tn.autocrm.common;

public final class Topics {
    /** Composant Dapr branché sur Kafka : évènements métier conservés et rejouables. */
    public static final String EVENTS = "events";
    /** Composant Dapr branché sur RabbitMQ : tâches à exécuter une fois, avec reprises. */
    public static final String TASKS = "tasks";

    public static final String CUSTOMERS = "customers";
    public static final String LEADS = "leads";
    public static final String APPOINTMENTS = "appointments";
    public static final String NOTIFICATIONS = "notifications";

    private Topics() {}
}
