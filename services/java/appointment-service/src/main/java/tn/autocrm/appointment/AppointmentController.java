package tn.autocrm.appointment;

import jakarta.validation.Valid;
import java.time.Clock;
import java.time.LocalDate;
import java.util.List;
import java.util.UUID;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PatchMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;
import tn.autocrm.appointment.Model.Appointment;
import tn.autocrm.appointment.Model.AppointmentInput;
import tn.autocrm.appointment.Model.StatusInput;
import tn.autocrm.common.CustomerClient;
import tn.autocrm.common.Showroom;

@RestController
@RequestMapping("/api/appointments")
class AppointmentController {

    private final AppointmentService service;
    private final AppointmentRepository repo;
    private final CustomerClient customers;
    private final Clock clock;

    AppointmentController(AppointmentService service, AppointmentRepository repo, CustomerClient customers, Clock clock) {
        this.service = service;
        this.repo = repo;
        this.customers = customers;
        this.clock = clock;
    }

    /** Rendez-vous à partir d'une date (aujourd'hui par défaut). */
    @GetMapping
    List<Appointment> upcoming(@RequestParam(required = false) LocalDate from,
                               @RequestParam(required = false) Showroom showroom,
                               @RequestParam(defaultValue = "100") int limit) {
        LocalDate start = from == null ? LocalDate.now(clock) : from;
        return repo.upcoming(start.atStartOfDay(), showroom, Math.clamp(limit, 1, 200));
    }

    @PostMapping
    @ResponseStatus(HttpStatus.CREATED)
    Appointment book(@Valid @RequestBody AppointmentInput input) {
        service.checkSlot(input.startAt());
        return service.book(input, customers.get(input.customerId()));
    }

    @PatchMapping("/{id}/status")
    Appointment close(@PathVariable UUID id, @Valid @RequestBody StatusInput input) {
        return service.close(id, input.status());
    }
}
