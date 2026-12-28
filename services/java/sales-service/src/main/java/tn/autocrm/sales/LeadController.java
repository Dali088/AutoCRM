package tn.autocrm.sales;

import jakarta.validation.Valid;
import java.util.List;
import java.util.UUID;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PatchMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;
import tn.autocrm.common.CloudEvent;
import tn.autocrm.common.CustomerClient;
import tn.autocrm.common.Subscription;
import tn.autocrm.common.Topics;
import tn.autocrm.sales.Model.CarModel;
import tn.autocrm.sales.Model.Lead;
import tn.autocrm.sales.Model.LeadInput;
import tn.autocrm.sales.Model.Quote;
import tn.autocrm.sales.Model.QuoteInput;
import tn.autocrm.sales.Model.StatusInput;

@RestController
class LeadController {

    private final LeadService service;
    private final LeadRepository repo;
    private final CustomerClient customers;

    LeadController(LeadService service, LeadRepository repo, CustomerClient customers) {
        this.service = service;
        this.repo = repo;
        this.customers = customers;
    }

    @GetMapping("/api/models")
    List<CarModel> models() {
        return repo.models();
    }

    @GetMapping("/api/leads")
    List<Lead> list(@RequestParam LeadStatus status, @RequestParam(defaultValue = "50") int limit) {
        return repo.list(status, Math.clamp(limit, 1, 200));
    }

    @GetMapping("/api/leads/{id}")
    Lead get(@PathVariable UUID id) {
        return service.get(id);
    }

    @PostMapping("/api/leads")
    @ResponseStatus(HttpStatus.CREATED)
    Lead create(@Valid @RequestBody LeadInput input) {
        // L'appel REST se fait avant la transaction, pour ne pas bloquer une connexion à la base.
        return service.create(input, customers.get(input.customerId()));
    }

    @PatchMapping("/api/leads/{id}/status")
    Lead changeStatus(@PathVariable UUID id, @Valid @RequestBody StatusInput input) {
        return service.changeStatus(id, input.status());
    }

    @GetMapping("/api/leads/{id}/quotes")
    List<Quote> quotes(@PathVariable UUID id) {
        return repo.quotes(id);
    }

    @PostMapping("/api/leads/{id}/quotes")
    @ResponseStatus(HttpStatus.CREATED)
    Lead quote(@PathVariable UUID id, @Valid @RequestBody QuoteInput input) {
        return service.quote(id, input.discount());
    }

    // --- Appelés uniquement par le sidecar Dapr ---

    @GetMapping("/dapr/subscribe")
    List<Subscription> subscriptions() {
        return List.of(new Subscription(Topics.EVENTS, Topics.APPOINTMENTS, "/events"));
    }

    @PostMapping("/events")
    void receive(@RequestBody CloudEvent event) {
        service.on(event.data());
    }
}
