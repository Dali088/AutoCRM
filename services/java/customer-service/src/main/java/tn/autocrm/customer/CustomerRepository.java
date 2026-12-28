package tn.autocrm.customer;

import java.sql.Timestamp;
import java.time.Instant;
import java.time.LocalDate;
import java.util.List;
import java.util.Optional;
import java.util.UUID;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Repository;
import tn.autocrm.customer.Model.Customer;
import tn.autocrm.customer.Model.CustomerInput;
import tn.autocrm.customer.Model.Interaction;
import tn.autocrm.customer.Model.InteractionType;
import tn.autocrm.customer.Model.Page;
import tn.autocrm.customer.Model.Vehicle;

@Repository
class CustomerRepository {

    private static final String SEARCH =
            " WHERE first_name || ' ' || last_name || ' ' || email || ' ' || phone ILIKE :q ESCAPE '\\' ";

    private final JdbcClient jdbc;

    CustomerRepository(JdbcClient jdbc) {
        this.jdbc = jdbc;
    }

    Page<Customer> search(String text, int limit, int offset) {
        String q = "%" + text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%";
        var items = jdbc.sql("SELECT * FROM customer" + SEARCH + "ORDER BY created_at DESC, id LIMIT :limit OFFSET :offset")
                .param("q", q).param("limit", limit).param("offset", offset).query(Customer.class).list();
        long total = jdbc.sql("SELECT count(*) FROM customer" + SEARCH).param("q", q).query(Long.class).single();
        return new Page<>(items, total);
    }

    Optional<Customer> find(UUID id) {
        return jdbc.sql("SELECT * FROM customer WHERE id = ?").param(id).query(Customer.class).optional();
    }

    void insert(UUID id, CustomerInput c) {
        jdbc.sql("INSERT INTO customer (id, first_name, last_name, email, phone, city) VALUES (?, ?, ?, ?, ?, ?)")
                .params(id, c.firstName(), c.lastName(), c.email(), c.phone(), c.city()).update();
    }

    boolean update(UUID id, CustomerInput c) {
        return jdbc.sql("UPDATE customer SET first_name = ?, last_name = ?, email = ?, phone = ?, city = ? WHERE id = ?")
                .params(c.firstName(), c.lastName(), c.email(), c.phone(), c.city(), id).update() == 1;
    }

    List<Vehicle> vehicles(UUID customerId) {
        return jdbc.sql("SELECT id, model, plate, purchased_on FROM vehicle WHERE customer_id = ? ORDER BY purchased_on DESC")
                .param(customerId).query(Vehicle.class).list();
    }

    void addVehicle(UUID customerId, String model, LocalDate purchasedOn) {
        jdbc.sql("INSERT INTO vehicle (id, customer_id, model, purchased_on) VALUES (?, ?, ?, ?)")
                .params(UUID.randomUUID(), customerId, model, purchasedOn).update();
    }

    List<Interaction> interactions(UUID customerId) {
        return jdbc.sql("""
                SELECT id, type, summary, occurred_at FROM interaction
                WHERE customer_id = ? ORDER BY occurred_at DESC LIMIT 100""")
                .param(customerId).query(Interaction.class).list();
    }

    void addInteraction(UUID customerId, InteractionType type, String summary, Instant at) {
        jdbc.sql("INSERT INTO interaction (id, customer_id, type, summary, occurred_at) VALUES (?, ?, ?, ?, ?)")
                .params(UUID.randomUUID(), customerId, type.name(), summary, Timestamp.from(at)).update();
    }
}
