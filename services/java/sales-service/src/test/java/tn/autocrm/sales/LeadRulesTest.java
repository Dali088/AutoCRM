package tn.autocrm.sales;

import static org.assertj.core.api.Assertions.assertThat;

import java.math.BigDecimal;
import org.junit.jupiter.api.Test;

class LeadRulesTest {

    @Test
    void pipelineOnlyMovesForward() {
        assertThat(LeadStatus.NEW.canMoveTo(LeadStatus.TEST_DRIVE)).isTrue();
        assertThat(LeadStatus.NEW.canMoveTo(LeadStatus.WON)).isFalse();
        assertThat(LeadStatus.NEGOTIATION.canMoveTo(LeadStatus.TEST_DRIVE)).isFalse();
        assertThat(LeadStatus.NEGOTIATION.canMoveTo(LeadStatus.WON)).isTrue();
    }

    @Test
    void closedLeadsNeverMove() {
        for (LeadStatus target : LeadStatus.values()) {
            assertThat(LeadStatus.WON.canMoveTo(target)).isFalse();
            assertThat(LeadStatus.LOST.canMoveTo(target)).isFalse();
        }
    }

    @Test
    void discountIsAppliedAndRounded() {
        assertThat(LeadService.total(new BigDecimal("89500"), new BigDecimal("5"))).isEqualByComparingTo("85025.00");
        assertThat(LeadService.total(new BigDecimal("48900"), BigDecimal.ZERO)).isEqualByComparingTo("48900");
        assertThat(LeadService.total(new BigDecimal("0.33"), new BigDecimal("50"))).isEqualByComparingTo("0.17");
    }
}
