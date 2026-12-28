# Image commune aux trois services Spring Boot :
#   docker build --build-arg SERVICE=customer-service -t autocrm/customer-service services/java
FROM maven:3.9-eclipse-temurin-25 AS build
WORKDIR /src
COPY . .
RUN --mount=type=cache,target=/root/.m2 mvn -q -B package

FROM eclipse-temurin:25-jre-alpine
ARG SERVICE
RUN adduser -D -u 10001 app
USER 10001
COPY --from=build /src/${SERVICE}/target/app.jar /app.jar
EXPOSE 8080
ENV JAVA_TOOL_OPTIONS="-XX:+UseSerialGC -XX:MaxRAMPercentage=50 -XX:TieredStopAtLevel=1 -XX:+UseCompactObjectHeaders -Xss512k"
ENTRYPOINT ["java", "-jar", "/app.jar"]
