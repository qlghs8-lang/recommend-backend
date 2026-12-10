import java.io.IOException;
import java.io.InputStream;
import java.lang.reflect.Method;
import java.lang.reflect.Modifier;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.security.CodeSource;
import java.security.SecureClassLoader;
import java.security.cert.Certificate;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Set;
import java.util.jar.JarFile;
import java.util.zip.ZipFile;

/** A local metadata probe. Never calls application methods or initializers. */
public final class IsolatedBootstrap {
    private static final String MAIN = "com.example.recommend.RecommendApplication";
    private static final List<String> ANCHORS = List.of(
        "org.springframework.boot.SpringApplication",
        "org.springframework.boot.autoconfigure.SpringBootApplication",
        "jakarta.persistence.Entity", "com.openai.client.OpenAIClient", "io.jsonwebtoken.Jwts");

    // No URLClassLoader: ignore JAR manifests, Class-Path and JarIndex entirely.
    private static final class ExplicitLoader extends SecureClassLoader implements AutoCloseable {
        private final Path classes;
        private final Set<String> appNames;
        private final List<JarFile> jars = new ArrayList<>();
        private final List<URL> origins = new ArrayList<>();
        private int defined;

        ExplicitLoader(Path release, List<String> names, List<String> jarNames) throws IOException {
            super(ClassLoader.getPlatformClassLoader());
            classes = release.resolve("classes").toRealPath();
            appNames = new HashSet<>(names);
            if (appNames.size() != names.size()) throw new IOException();
            try {
                for (String name : jarNames) {
                    if (!name.matches("[A-Za-z0-9_.$/-]+") || name.startsWith("/")
                        || name.contains("..") || !name.endsWith(".jar")) throw new IOException();
                    Path path = release.resolve("dependencies").resolve(name).toRealPath();
                    if (!path.startsWith(release.resolve("dependencies"))) throw new IOException();
                    jars.add(new JarFile(path.toFile(), false, ZipFile.OPEN_READ, Runtime.version()));
                    origins.add(path.toUri().toURL());
                }
            } catch (IOException | RuntimeException error) {
                close();throw error;
            }
        }

        private byte[] bounded(InputStream stream) throws IOException {
            try (stream) {
                byte[] bytes = stream.readNBytes(4 * 1024 * 1024 + 1);
                if (bytes.length == 0 || bytes.length > 4 * 1024 * 1024) throw new IOException();
                return bytes;
            }
        }

        @Override protected Class<?> findClass(String name) throws ClassNotFoundException {
            if (!name.matches("[A-Za-z0-9_.$-]+") || name.contains("..") || ++defined > 4096)
                throw new ClassNotFoundException();
            String entry = name.replace('.', '/') + ".class";
            try {
                byte[] bytes;
                URL origin;
                if (appNames.contains(name)) {
                    Path path = classes.resolve(entry).toRealPath();
                    if (!path.startsWith(classes)) throw new IOException();
                    bytes = bounded(Files.newInputStream(path));origin = classes.toUri().toURL();
                } else {
                    bytes = null;origin = null;
                    for (int i = 0; i < jars.size(); i++) {
                        var member = jars.get(i).getJarEntry(entry);
                        if (member != null) {
                            bytes = bounded(jars.get(i).getInputStream(member));origin = origins.get(i);break;
                        }
                    }
                    if (bytes == null) throw new ClassNotFoundException();
                }
                return defineClass(name, bytes, 0, bytes.length, new CodeSource(origin, (Certificate[]) null));
            } catch (IOException error) { throw new ClassNotFoundException(); }
        }

        void appOrigin(Class<?> type) throws Exception {
            if (type.getClassLoader() != this || !type.getProtectionDomain().getCodeSource().getLocation()
                .equals(classes.toUri().toURL())) throw new IOException();
        }

        void jarOrigin(Class<?> type) throws IOException {
            if (type.getClassLoader() != this || !origins.contains(type.getProtectionDomain().getCodeSource().getLocation()))
                throw new IOException();
        }

        @Override public void close() throws IOException {
            IOException first = null;
            for (JarFile jar : jars) {
                try { jar.close(); } catch (IOException error) { if (first == null) first = error; }
            }
            if (first != null) throw first;
        }
    }

    public static void main(String[] args) throws Exception {
        if (args.length != 4 || Runtime.version().feature() != 17) throw new IOException();
        Path release = Path.of(args[0]).toRealPath();
        List<String> names = Files.readAllLines(Path.of(args[1]), StandardCharsets.UTF_8);
        List<String> jars = Files.readAllLines(Path.of(args[2]), StandardCharsets.UTF_8);
        if (names.isEmpty() || names.size() > 2048 || jars.isEmpty() || jars.size() > 256 || !names.contains(MAIN))
            throw new IOException();
        try (ExplicitLoader loader = new ExplicitLoader(release, names, jars)) {
            for (String name : names) loader.appOrigin(Class.forName(name, false, loader));
            Class<?> main = Class.forName(MAIN, false, loader);
            Method method = main.getDeclaredMethod("main", String[].class);
            if (method.getReturnType() != void.class || !Modifier.isPublic(method.getModifiers())
                || !Modifier.isStatic(method.getModifiers())) throw new IOException();
            for (String name : ANCHORS) loader.jarOrigin(Class.forName(name, false, loader));
        }
        String result = "{\"schemaVersion\":1,\"status\":\"ISOLATED_BOOTSTRAP_METADATA_ONLY\","
            + "\"applicationClassesLoaded\":" + names.size() + ",\"dependencyAnchorsLoaded\":5,"
            + "\"mainSignatureVerified\":true,\"explicitOriginsVerified\":true,"
            + "\"applicationInitializationRequested\":false,\"mainInvoked\":false}";
        Files.writeString(Path.of(args[3]), result, StandardCharsets.UTF_8, StandardOpenOption.CREATE_NEW);
    }
}
