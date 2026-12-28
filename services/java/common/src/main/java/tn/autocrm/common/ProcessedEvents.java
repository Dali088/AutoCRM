package tn.autocrm.common;

import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Component;
import org.springframework.transaction.annotation.Propagation;
import org.springframework.transaction.annotation.Transactional;

@Component
public class ProcessedEvents {

    private final JdbcClient jdbc;

    ProcessedEvents(JdbcClient jdbc) {
        this.jdbc = jdbc;
    }

    /** @return faux si l'évènement a déjà été traité. À appeler dans la transaction du traitement. */
    @Transactional(propagation = Propagation.MANDATORY)
    public boolean firstTime(Event event) {
        return jdbc.sql("INSERT INTO processed_event (event_id) VALUES (?) ON CONFLICT DO NOTHING")
                .param(event.eventId()).update() == 1;
    }
}
