package tn.autocrm.sales;

import java.math.BigDecimal;
import java.util.List;
import java.util.Optional;
import java.util.UUID;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Repository;
import tn.autocrm.common.Showroom;
import tn.autocrm.sales.Model.CarModel;
import tn.autocrm.sales.Model.Lead;
import tn.autocrm.sales.Model.Quote;
import tn.autocrm.sales.Model.Source;

@Repository
class LeadRepository {

    private static final String SELECT = """
            SELECT l.*, m.name AS model, m.price AS model_price
            FROM lead l JOIN car_model m ON m.code = l.model_code """;

    private final JdbcClient jdbc;

    LeadRepository(JdbcClient jdbc) {
        this.jdbc = jdbc;
    }

    List<CarModel> models() {
        return jdbc.sql("SELECT code, name, price FROM car_model ORDER BY price").query(CarModel.class).list();
    }

    boolean modelExists(String code) {
        return jdbc.sql("SELECT EXISTS (SELECT 1 FROM car_model WHERE code = ?)").param(code)
                .query(Boolean.class).single();
    }

    List<Lead> list(LeadStatus status, int limit) {
        return jdbc.sql(SELECT + " WHERE l.status = ? ORDER BY l.updated_at DESC LIMIT ?")
                .params(status.name(), limit).query(Lead.class).list();
    }

    Optional<Lead> find(UUID id) {
        return jdbc.sql(SELECT + " WHERE l.id = ?").param(id).query(Lead.class).optional();
    }

    /** Verrouille la ligne : deux vendeurs ne peuvent pas changer le même lead en même temps. */
    Optional<Lead> findForUpdate(UUID id) {
        return jdbc.sql(SELECT + " WHERE l.id = ? FOR UPDATE OF l").param(id).query(Lead.class).optional();
    }

    Optional<Lead> findOpenForUpdate(UUID customerId, String modelCode) {
        return jdbc.sql(SELECT + " WHERE l.customer_id = ? AND l.model_code = ? AND l.status NOT IN ('WON', 'LOST') FOR UPDATE OF l")
                .params(customerId, modelCode).query(Lead.class).optional();
    }

    /** @return faux si ce client a déjà un lead ouvert pour ce modèle. */
    boolean insert(UUID id, UUID customerId, String name, String email, String modelCode, Showroom showroom,
                   Source source, BigDecimal budget, LeadStatus status) {
        return jdbc.sql("""
                INSERT INTO lead (id, customer_id, customer_name, customer_email, model_code, showroom, source, budget, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT (customer_id, model_code) WHERE status NOT IN ('WON', 'LOST') DO NOTHING""")
                .params(id, customerId, name, email, modelCode, showroom.name(), source.name(), budget, status.name())
                .update() == 1;
    }

    void setStatus(UUID id, LeadStatus status) {
        jdbc.sql("UPDATE lead SET status = ?, updated_at = now() WHERE id = ?").params(status.name(), id).update();
    }

    List<Quote> quotes(UUID leadId) {
        return jdbc.sql("SELECT id, price, discount, total, created_at FROM quote WHERE lead_id = ? ORDER BY created_at DESC")
                .param(leadId).query(Quote.class).list();
    }

    void addQuote(UUID leadId, BigDecimal price, BigDecimal discount, BigDecimal total) {
        jdbc.sql("INSERT INTO quote (id, lead_id, price, discount, total) VALUES (?, ?, ?, ?, ?)")
                .params(UUID.randomUUID(), leadId, price, discount, total).update();
        jdbc.sql("UPDATE lead SET amount = ? WHERE id = ?").params(total, leadId).update();
    }
}
