package tn.autocrm.common;

import java.net.http.HttpClient;
import java.time.Clock;
import java.time.Duration;
import java.time.ZoneId;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.http.client.JdkClientHttpRequestFactory;
import org.springframework.scheduling.annotation.EnableScheduling;
import org.springframework.web.client.RestClient;

@Configuration
@EnableScheduling
public class CommonConfig {

    public static final ZoneId ZONE = ZoneId.of("Africa/Tunis");

    @Bean
    Clock clock() {
        return Clock.system(ZONE);
    }

    /** Client HTTP avec délais courts : un service lent ne doit pas bloquer les autres. */
    public static RestClient restClient(RestClient.Builder builder, String baseUrl) {
        return restClient(builder, baseUrl, Duration.ofSeconds(5));
    }

    public static RestClient restClient(RestClient.Builder builder, String baseUrl, Duration readTimeout) {
        var http = HttpClient.newBuilder()
                .version(HttpClient.Version.HTTP_1_1)
                .connectTimeout(Duration.ofSeconds(2))
                .build();
        var factory = new JdkClientHttpRequestFactory(http);
        factory.setReadTimeout(readTimeout);
        return builder.clone().baseUrl(baseUrl).requestFactory(factory).build();
    }
}
