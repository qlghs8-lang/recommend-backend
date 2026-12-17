import java.net.URI;
import java.net.http.*;
import java.time.Duration;

/** No dependencies, credentials or response output. */
public final class ReadinessProbe {
    public static void main(String[] args) {
        try {
            var client = HttpClient.newBuilder().connectTimeout(Duration.ofSeconds(2)).build();
            var response = client.send(HttpRequest.newBuilder(URI.create("http://127.0.0.1:8080/api/health/ready"))
                    .timeout(Duration.ofSeconds(4)).GET().build(), HttpResponse.BodyHandlers.discarding());
            System.exit(response.statusCode() == 200 ? 0 : 1);
        } catch (Exception error) { System.exit(1); }
    }
}
