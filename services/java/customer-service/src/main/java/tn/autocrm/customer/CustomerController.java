package tn.autocrm.customer;

import jakarta.validation.Valid;
import java.util.List;
import java.util.UUID;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;
import tn.autocrm.customer.Model.Customer;
import tn.autocrm.customer.Model.CustomerInput;
import tn.autocrm.customer.Model.Interaction;
import tn.autocrm.customer.Model.InteractionInput;
import tn.autocrm.customer.Model.Page;
import tn.autocrm.customer.Model.Vehicle;

@RestController
@RequestMapping("/api/customers")
class CustomerController {

    private final CustomerService service;
    private final CustomerRepository repo;
    private final CustomerCache cache;

    CustomerController(CustomerService service, CustomerRepository repo, CustomerCache cache) {
        this.service = service;
        this.repo = repo;
        this.cache = cache;
    }

    @GetMapping
    Page<Customer> search(@RequestParam(defaultValue = "") String q,
                          @RequestParam(defaultValue = "50") int limit,
                          @RequestParam(defaultValue = "0") int offset) {
        return repo.search(q, Math.clamp(limit, 1, 200), Math.max(offset, 0));
    }

    @GetMapping("/{id}")
    Customer get(@PathVariable UUID id) {
        return cache.get(id).orElseGet(() -> {
            Customer customer = service.get(id);
            cache.put(customer);
            return customer;
        });
    }

    @PostMapping
    @ResponseStatus(HttpStatus.CREATED)
    Customer create(@Valid @RequestBody CustomerInput input) {
        return service.create(input);
    }

    @PutMapping("/{id}")
    Customer update(@PathVariable UUID id, @Valid @RequestBody CustomerInput input) {
        Customer customer = service.update(id, input);
        cache.evict(id); // après la validation de la transaction
        return customer;
    }

    @GetMapping("/{id}/vehicles")
    List<Vehicle> vehicles(@PathVariable UUID id) {
        return repo.vehicles(id);
    }

    @GetMapping("/{id}/interactions")
    List<Interaction> interactions(@PathVariable UUID id) {
        return repo.interactions(id);
    }

    @PostMapping("/{id}/interactions")
    @ResponseStatus(HttpStatus.CREATED)
    void addInteraction(@PathVariable UUID id, @Valid @RequestBody InteractionInput input) {
        service.addInteraction(id, input);
    }
}
