FROM maven:3-eclipse-temurin-17 AS build
WORKDIR /build
COPY pom.xml .
COPY src/main/java ./src/main/java
COPY src/main/resources/redis ./src/main/resources/redis
COPY src/main/resources/catalog ./src/main/resources/catalog
# Never bake the developer's application.properties or environment files into the image.
COPY deploy/application.properties ./src/main/resources/application.properties
COPY deploy/ReadinessProbe.java ./ReadinessProbe.java
RUN mvn -B -Dmaven.test.skip=true package && javac -d /probe ReadinessProbe.java

FROM eclipse-temurin:17-jre-jammy
WORKDIR /app
RUN mkdir -p /app/uploads && chown -R 10001:10001 /app
COPY --from=build --chown=10001:10001 /build/target/recommend-0.0.1-SNAPSHOT.jar /app/app.jar
COPY --from=build /probe/ReadinessProbe.class /app/probe/ReadinessProbe.class
USER 10001:10001
EXPOSE 8080
HEALTHCHECK --interval=10s --timeout=5s --start-period=60s --retries=5 CMD ["java", "-cp", "/app/probe", "ReadinessProbe"]
ENTRYPOINT ["java", "-jar", "/app/app.jar"]
