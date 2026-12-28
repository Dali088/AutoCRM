package tn.autocrm.customer;

import java.util.List;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RestController;
import tn.autocrm.common.CloudEvent;
import tn.autocrm.common.Subscription;
import tn.autocrm.common.Topics;

/** Points d'entrée appelés uniquement par le sidecar Dapr. Une erreur 5xx provoque une nouvelle livraison. */
@RestController
class EventController {

    private final CustomerService service;

    EventController(CustomerService service) {
        this.service = service;
    }

    @GetMapping("/dapr/subscribe")
    List<Subscription> subscriptions() {
        return List.of(new Subscription(Topics.EVENTS, Topics.LEADS, "/events"),
                new Subscription(Topics.EVENTS, Topics.APPOINTMENTS, "/events"));
    }

    @PostMapping("/events")
    void receive(@RequestBody CloudEvent event) {
        service.on(event.data());
    }
}
