package tn.autocrm.sales;

/** Pipeline de vente. Un lead gagné ou perdu est définitivement clos. */
enum LeadStatus {
    NEW, TEST_DRIVE, NEGOTIATION, WON, LOST;

    boolean isOpen() {
        return this != WON && this != LOST;
    }

    boolean canMoveTo(LeadStatus target) {
        return switch (this) {
            case NEW -> target == TEST_DRIVE || target == NEGOTIATION || target == LOST;
            case TEST_DRIVE -> target == NEGOTIATION || target == LOST;
            case NEGOTIATION -> target == WON || target == LOST;
            case WON, LOST -> false;
        };
    }
}
