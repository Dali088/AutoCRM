package tn.autocrm.common;

import com.fasterxml.jackson.annotation.JsonIgnoreProperties;
import java.util.UUID;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Component;
import org.springframework.web.client.HttpClientErrorException;
import org.springframework.web.client.RestClient;
import org.springframework.web.client.RestClientException;
import org.springframework.web.server.ResponseStatusException;

/** Appel REST synchrone vers customer-service (chiffré et tracé par Istio dans Kubernetes). */
@Component
public class CustomerClient {

    @JsonIgnoreProperties(ignoreUnknown = true)
    public record Customer(UUID id, String firstName, String lastName, String email) {
        public String fullName() {
            return firstName + " " + lastName;
        }
    }

    private final RestClient http;

    CustomerClient(RestClient.Builder builder, @Value("${customer-service.url}") String url) {
        this.http = CommonConfig.restClient(builder, url);
    }

    public Customer get(UUID id) {
        try {
            return http.get().uri("/api/customers/{id}", id).retrieve().body(Customer.class);
        } catch (HttpClientErrorException.NotFound e) {
            throw new ResponseStatusException(HttpStatus.UNPROCESSABLE_CONTENT, "Client inconnu : " + id);
        } catch (RestClientException e) {
            throw new ResponseStatusException(HttpStatus.SERVICE_UNAVAILABLE,
                    "Le service client est momentanément indisponible", e);
        }
    }
}
