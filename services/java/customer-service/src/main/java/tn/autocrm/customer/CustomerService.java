package tn.autocrm.customer;

import java.time.Clock;
import java.time.Instant;
import java.time.LocalDate;
import java.util.UUID;
import org.springframework.dao.DuplicateKeyException;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.server.ResponseStatusException;
import tn.autocrm.common.CommonConfig;
import tn.autocrm.common.Event;
import tn.autocrm.common.Outbox;
import tn.autocrm.common.ProcessedEvents;
import tn.autocrm.common.Topics;
import tn.autocrm.customer.Model.Customer;
import tn.autocrm.customer.Model.CustomerInput;
import tn.autocrm.customer.Model.InteractionInput;
import tn.autocrm.customer.Model.InteractionType;

@Service
class CustomerService {

    private final CustomerRepository repo;
    private final Outbox outbox;
    private final ProcessedEvents processed;
    private final Clock clock;

    CustomerService(CustomerRepository repo, Outbox outbox, ProcessedEvents processed, Clock clock) {
        this.repo = repo;
        this.outbox = outbox;
        this.processed = processed;
        this.clock = clock;
    }

    Customer get(UUID id) {
        return repo.find(id).orElseThrow(CustomerService::notFound);
    }

    @Transactional
    public Customer create(CustomerInput input) {
        UUID id = UUID.randomUUID();
        try {
            repo.insert(id, input);
        } catch (DuplicateKeyException e) {
            throw emailTaken();
        }
        Customer customer = get(id);
        outbox.event(Topics.CUSTOMERS, "customer.created", id, customer);
        return customer;
    }

    @Transactional
    public Customer update(UUID id, CustomerInput input) {
        try {
            if (!repo.update(id, input)) {
                throw notFound();
            }
        } catch (DuplicateKeyException e) {
            throw emailTaken();
        }
        Customer customer = get(id);
        outbox.event(Topics.CUSTOMERS, "customer.updated", id, customer);
        return customer;
    }

    @Transactional
    public void addInteraction(UUID id, InteractionInput input) {
        get(id);
        repo.addInteraction(id, input.type(), input.summary(), clock.instant());
    }

    /** Complète l'historique du client à partir de ce qui se passe dans les autres services. */
    @Transactional
    public void on(Event event) {
        UUID customerId = event.uuid("customerId");
        if (!processed.firstTime(event) || repo.find(customerId).isEmpty()) {
            return;
        }
        Instant at = event.occurredAt();
        String model = event.text("model");
        String showroom = event.text("showroom");
        switch (event.type()) {
            case "lead.created" -> log(customerId, InteractionType.LEAD, "Intéressé par " + model + " (" + showroom + ")", at);
            case "lead.quoted" -> log(customerId, InteractionType.LEAD, "Devis pour " + model + " : " + event.text("amount") + " DT", at);
            case "lead.lost" -> log(customerId, InteractionType.LEAD, "Opportunité perdue : " + model, at);
            case "lead.won" -> {
                log(customerId, InteractionType.PURCHASE, "Achat de " + model + " : " + event.text("amount") + " DT", at);
                repo.addVehicle(customerId, model, LocalDate.ofInstant(at, CommonConfig.ZONE));
            }
            case "appointment.booked" -> log(customerId, InteractionType.APPOINTMENT, label(event) + " réservé pour le " + when(event), at);
            case "appointment.done" -> log(customerId, InteractionType.APPOINTMENT, label(event) + " effectué", at);
            case "appointment.cancelled" -> log(customerId, InteractionType.APPOINTMENT, label(event) + " annulé", at);
            default -> { }
        }
    }

    private void log(UUID customerId, InteractionType type, String summary, Instant at) {
        repo.addInteraction(customerId, type, summary, at);
    }

    private static String label(Event event) {
        return ("TEST_DRIVE".equals(event.text("type")) ? "Essai " : "Entretien ") + event.text("model")
                + " (" + event.text("showroom") + ")";
    }

    private static String when(Event event) {
        return event.text("startAt").replace('T', ' ');
    }

    private static ResponseStatusException notFound() {
        return new ResponseStatusException(HttpStatus.NOT_FOUND, "Client introuvable");
    }

    private static ResponseStatusException emailTaken() {
        return new ResponseStatusException(HttpStatus.CONFLICT, "Un client utilise déjà cet e-mail");
    }
}
