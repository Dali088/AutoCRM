package tn.autocrm.sales;

import io.micrometer.core.instrument.MeterRegistry;
import java.math.BigDecimal;
import java.math.RoundingMode;
import java.util.UUID;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.server.ResponseStatusException;
import tn.autocrm.common.CustomerClient.Customer;
import tn.autocrm.common.Event;
import tn.autocrm.common.Outbox;
import tn.autocrm.common.ProcessedEvents;
import tn.autocrm.common.Showroom;
import tn.autocrm.common.Topics;
import tn.autocrm.sales.Model.Lead;
import tn.autocrm.sales.Model.LeadInput;
import tn.autocrm.sales.Model.Source;

@Service
class LeadService {

    private final LeadRepository repo;
    private final Outbox outbox;
    private final ProcessedEvents processed;
    private final MeterRegistry metrics;

    LeadService(LeadRepository repo, Outbox outbox, ProcessedEvents processed, MeterRegistry metrics) {
        this.repo = repo;
        this.outbox = outbox;
        this.processed = processed;
        this.metrics = metrics;
    }

    Lead get(UUID id) {
        return repo.find(id).orElseThrow(LeadService::notFound);
    }

    @Transactional
    public Lead create(LeadInput input, Customer customer) {
        if (!repo.modelExists(input.modelCode())) {
            throw new ResponseStatusException(HttpStatus.UNPROCESSABLE_CONTENT, "Modèle inconnu : " + input.modelCode());
        }
        UUID id = UUID.randomUUID();
        if (!repo.insert(id, customer.id(), customer.fullName(), customer.email(), input.modelCode(),
                input.showroom(), input.source(), input.budget(), LeadStatus.NEW)) {
            throw conflict("Ce client a déjà un lead ouvert pour ce modèle");
        }
        return publish("lead.created", id);
    }

    @Transactional
    public Lead changeStatus(UUID id, LeadStatus target) {
        Lead lead = lock(id);
        if (!lead.status().canMoveTo(target)) {
            throw conflict("Passage impossible de " + lead.status() + " à " + target);
        }
        if (target == LeadStatus.WON && lead.amount() == null) {
            throw conflict("Un devis est obligatoire avant de conclure la vente");
        }
        return move(lead, target);
    }

    /** Un devis fait entrer le lead en négociation et prévient le client. */
    @Transactional
    public Lead quote(UUID id, BigDecimal discount) {
        Lead lead = lock(id);
        if (!lead.status().isOpen()) {
            throw conflict("Ce lead est clos");
        }
        BigDecimal total = total(lead.modelPrice(), discount);
        repo.addQuote(id, lead.modelPrice(), discount, total);
        repo.setStatus(id, LeadStatus.NEGOTIATION);
        outbox.notifyCustomer(lead.customerId(), lead.customerEmail(), "Votre devis " + lead.model(),
                "Bonjour " + lead.customerName() + ", votre devis pour " + lead.model() + " est de " + total + " DT.");
        return publish("lead.quoted", id);
    }

    /** Une demande d'essai fait avancer le lead existant, ou en crée un nouveau. */
    @Transactional
    public void on(Event event) {
        if (!processed.firstTime(event) || !"appointment.booked".equals(event.type())
                || !"TEST_DRIVE".equals(event.text("type"))) {
            return;
        }
        UUID customerId = event.uuid("customerId");
        String modelCode = event.text("modelCode");
        UUID id = UUID.randomUUID();
        if (repo.insert(id, customerId, event.text("customerName"), event.text("customerEmail"), modelCode,
                Showroom.valueOf(event.text("showroom")), Source.TEST_DRIVE, null, LeadStatus.TEST_DRIVE)) {
            publish("lead.created", id);
            return;
        }
        repo.findOpenForUpdate(customerId, modelCode)
                .filter(lead -> lead.status() == LeadStatus.NEW)
                .ifPresent(lead -> move(lead, LeadStatus.TEST_DRIVE));
    }

    static BigDecimal total(BigDecimal price, BigDecimal discountPercent) {
        return price.multiply(BigDecimal.valueOf(100).subtract(discountPercent))
                .divide(BigDecimal.valueOf(100), 2, RoundingMode.HALF_UP);
    }

    private Lead move(Lead lead, LeadStatus target) {
        repo.setStatus(lead.id(), target);
        if (target == LeadStatus.WON) {
            outbox.notifyCustomer(lead.customerId(), lead.customerEmail(), "Félicitations !",
                    "Bonjour " + lead.customerName() + ", merci pour l'achat de votre " + lead.model() + ".");
        }
        return publish(switch (target) {
            case WON -> "lead.won";
            case LOST -> "lead.lost";
            default -> "lead.updated";
        }, lead.id());
    }

    private Lead publish(String type, UUID id) {
        Lead lead = get(id);
        outbox.event(Topics.LEADS, type, id, lead);
        metrics.counter("crm.leads", "event", type, "showroom", lead.showroom().name()).increment();
        return lead;
    }

    private Lead lock(UUID id) {
        return repo.findForUpdate(id).orElseThrow(LeadService::notFound);
    }

    private static ResponseStatusException notFound() {
        return new ResponseStatusException(HttpStatus.NOT_FOUND, "Lead introuvable");
    }

    private static ResponseStatusException conflict(String message) {
        return new ResponseStatusException(HttpStatus.CONFLICT, message);
    }
}
