package com.example.recommend.chat.config;

import com.example.recommend.chat.client.*;
import tools.jackson.databind.json.JsonMapper;
import java.util.*;
import java.util.concurrent.*;
import java.nio.charset.StandardCharsets;

/** Reuse the regression server's loopback binding and synthetic 10/3 usage envelope. */
public final class Qa5Provider implements AutoCloseable {
    private final OpenAiClientTest mock = new OpenAiClientTest();
    private final JsonMapper json = JsonMapper.builder().build();
    public final AiClient client;
    public Qa5Provider() throws Exception {
        mock.setUp();
        var p = new AiProperties();
        p.setApiKey("synthetic"); p.setModel("test-model");
        client = new OpenAiClient(AiConfig.createSdk(p,
                "http://127.0.0.1:" + mock.server.getAddress().getPort() + "/v1"), p);
    }
    public void plan(String fields) {
        answer("""
            {"composition":{"requests":[{%s}],"comparison":false,"splitAfter":null},"constraints":[]}
            """.formatted(fields));
    }
    public void answer(String text) {
        mock.responses.add(mock.body.replace("\"일반 추천입니다.\"", json.writeValueAsString(text)));
    }
    public void tool() {
        var root = json.readTree(mock.body).deepCopy();
        ((tools.jackson.databind.node.ObjectNode)root).putArray("output").addObject()
            .put("id","fc_test").put("type","function_call").put("call_id","qa5")
            .put("name","search_catalog").put("arguments","{\"query\":\"SF 영화\"}").put("status","completed");
        mock.responses.add(root.toString());
    }
    public int count() { return mock.calls.get(); }
    public void status(int status) { mock.status = status; }
    public void delay(int millis) { mock.responseDelayMillis = millis; }
    public List<Integer> bytes(int from) {
        if (!mock.responses.isEmpty()) throw new AssertionError("unused replies");
        return mock.requests.stream().skip(from).map(s -> s.getBytes(StandardCharsets.UTF_8).length).toList();
    }
    public void close() { client.close(); mock.close(); }
}
