package com.example.recommend.chat.client;

import com.example.recommend.chat.service.ChatException;
import com.example.recommend.chat.domain.FranchiseContext;
import tools.jackson.core.StreamReadFeature;
import tools.jackson.databind.DeserializationFeature;
import tools.jackson.databind.JsonNode;
import tools.jackson.databind.json.JsonMapper;
import java.util.*;
import java.util.regex.Pattern;

/** Compact provider wire format. Only the server reconstructs executable question spans. */
public final class ClassifierPlan {
    private ClassifierPlan() { }

    enum Check { SDK, STATUS, USAGE, OUTPUT_ITEM, OUTPUT_TEXT, JSON, ENVELOPE, MODE, STRUCTURE,
        SPLIT, OPERATION, CLARIFICATION, DIALOGUE, TRENDING, MEDIA_PAIR, MEDIA_EVIDENCE,
        INTENT, CONSTRAINT, STUDIO, PLAN, CONDITION_EVIDENCE, PRESENTATION }

    // One instance per call. Never retain model data or exception messages.
    static final class Validation {
        Check check = Check.SDK;
    }
    private static final JsonMapper JSON = JsonMapper.builder()
            .enable(StreamReadFeature.STRICT_DUPLICATE_DETECTION)
            .enable(DeserializationFeature.FAIL_ON_TRAILING_TOKENS).build();
    private static final Set<String> LIVE_DETAIL = Set.of("route", "media", "mediaSource", "title", "contentId", "releaseYear", "referenceTurn", "referencePosition");
    private static final Set<String> DETAIL = Set.of("route", "media", "title", "contentId", "releaseYear", "referenceTurn", "referencePosition");
    private static final Set<String> REFERENCE = Set.of("route", "referenceTurn", "referencePosition");
    private static final Set<String> LIST = Set.of("route", "media");
    private static final Set<String> RECOMMENDATION = Set.of("route", "media", "mediaSource");

    private static boolean recommendation(ChatIntent.Route route) {
        return route == ChatIntent.Route.RECOMMEND || route == ChatIntent.Route.PERSONALIZED;
    }
    private static boolean criteriaRoute(ChatIntent.Route route){return recommendation(route)||route==ChatIntent.Route.TRENDING;}

    public static Map<String, Object> operationSchema() {
        return operationSchema(false, false);
    }

    private static Map<String, Object> operationSchema(boolean compound, boolean choices) {
        var route = Map.<String, Object>of("type", "string", "enum", Arrays.stream(ChatIntent.Route.values())
                .filter(r -> r != ChatIntent.Route.DETAIL && r != ChatIntent.Route.RATIONALE
                        && r != ChatIntent.Route.CLARIFY && r != ChatIntent.Route.DISCUSS && r!=ChatIntent.Route.TRENDING
                        && r != ChatIntent.Route.COLLECTION && !recommendation(r) && !r.name().startsWith("LIST_"))
                .filter(r -> !compound || r == ChatIntent.Route.EXPLAIN)
                .map(Enum::name).toList());
        var variants = new ArrayList<>(List.of(
                object(Map.of("route", route)),
                object(Map.of("route", Map.of("type", "string", "enum", List.of("LIST_LIKE", "LIST_DISLIKE", "LIST_BOOKMARK")),
                        "media", Map.of("type", "string", "enum", List.of("ANY", "MOVIE", "TV")))),
                detailOperationSchema(Locator.REFERENCE),
                object(Map.of("route", Map.of("type", "string", "enum", List.of("RATIONALE")),
                        "referenceTurn", Map.of("type", "integer", "minimum", 1, "maximum", 6),
                        "referencePosition", Map.of("type", "integer", "minimum", 0, "maximum", 5))),
                discoverySchema(false, false)));
        if (!compound && choices) {
            variants.add(object(Map.of("route", Map.of("type", "string", "enum", List.of("SELECT_RELEASE")),
                    "order", Map.of("type", "string", "enum", List.of("EARLIEST", "LATEST")),
                    "source", Map.of("type", "string", "minLength", 1, "maxLength", 160),
                    "media", Map.of("type", "string", "enum", List.of("ANY", "MOVIE", "TV")),
                    "mediaSource", Map.of("type", List.of("string", "null"), "minLength", 1, "maxLength", 100),
                    "releaseYear", Map.of("type", List.of("integer", "null"), "minimum", 1800, "maximum", 2200))));
        }
        if (!compound) {
            var reasons = Arrays.stream(Clarification.Reason.values()).map(Enum::name).toList();
            variants.add(object(Map.of("route", Map.of("type", "string", "enum", List.of("CLARIFY")),
                    "reason", Map.of("type", "string", "enum", reasons),
                    "source", Map.of("type", "string", "minLength", 1, "maxLength", 100))));
            variants.add(object(Map.of("route", Map.of("type", "string", "enum", List.of("DISCUSS")),
                    "act", Map.of("type", "string", "enum", List.of("IMPRESSION", "PREFERENCE")),
                    "aspect", Map.of("type", "string", "enum", List.of("PACE", "TONE", "STORY", "CHARACTERS", "GENRE", "GENERAL")),
                    "source", Map.of("type", "string", "minLength", 1, "maxLength", 160))));
            variants.add(discoverySchema(true, false));
            variants.add(object(Map.of("route", Map.of("type", "string", "enum", List.of("COLLECTION")),
                    "title", Map.of("type", "string", "minLength", 2, "maxLength", 100))));
            variants.add(object(Map.of("route", Map.of("type", "string", "enum", List.of("CLARIFY")),
                    "reason", Map.of("type", "null"), "source", Map.of("type", "null"))));
            variants.add(discoverySchema(true, true));
        }
        variants.add(discoverySchema(false, true));
        variants.add(detailOperationSchema(Locator.TITLE));
        variants.add(detailOperationSchema(Locator.ID));
        return Map.of("anyOf", variants);
    }

    // Bind the quote to the media choice during decoding, before checking its provenance.
    private static Map<String, Object> discoverySchema(boolean trending, boolean unrestricted) {
        var fields = new LinkedHashMap<String, Object>();
        fields.put("route", Map.of("type", "string", "enum", trending ? List.of("TRENDING") : List.of("RECOMMEND", "PERSONALIZED")));
        fields.put("mode", Map.of("type", "string", "enum", List.of("NEW", "CONTINUE", "RESET")));
        fields.put("media", Map.of("type", "string", "enum", unrestricted ? List.of("ANY") : List.of("MOVIE", "TV")));
        fields.put("mediaSource", unrestricted ? Map.of("type", "null") : Map.of("type", "string", "minLength", 1, "maxLength", 100));
        if (trending) {
            fields.put("window", Map.of("type", "string", "enum", List.of("DAY", "WEEK")));
            fields.put("windowSource", Map.of("type", List.of("string", "null"), "minLength", 1, "maxLength", 160));
            fields.put("source", Map.of("type", "string", "minLength", 1, "maxLength", 160));
        }
        return object(fields);
    }

    private enum Locator { REFERENCE, TITLE, ID }

    // Match ChatIntent's exclusive locators during decoding. Historical attributes
    // identify a displayed position and must never become a new catalog lookup.
    private static Map<String, Object> detailOperationSchema(Locator locator) {
        var absent = Map.of("type", "null");
        boolean reference = locator == Locator.REFERENCE;
        return object(Map.of("route", Map.of("type", "string", "enum", List.of("DETAIL")),
                "title", locator == Locator.TITLE ? Map.of("type", "string", "minLength", 1, "maxLength", 200) : absent,
                "contentId", locator == Locator.ID ? Map.of("type", "integer", "minimum", 1) : absent,
                "media", Map.of("type", "string", "enum", reference ? List.of("ANY") : List.of("ANY", "MOVIE", "TV")),
                "mediaSource", reference ? absent : Map.of("type", List.of("string", "null"), "minLength", 1, "maxLength", 100),
                "releaseYear", reference ? absent : Map.of("type", List.of("integer", "null"), "minimum", 1800, "maximum", 2200),
                "referenceTurn", reference ? Map.of("type", "integer", "minimum", 1, "maximum", 6) : absent,
                "referencePosition", reference ? Map.of("type", "integer", "minimum", 0, "maximum", FranchiseContext.MAX_WORKS) : absent));
    }

    private static Map<String, Object> object(Map<String, Object> properties) {
        // Structured decoding follows property order. Every union branch must decide route FIRST.
        // Map.of iteration order can vary between JVMs and bias branch selection before route is emitted.
        var ordered = new LinkedHashMap<String, Object>();
        for (String field : List.of("route", "order", "mode", "title", "contentId", "media", "mediaSource", "window", "windowSource", "releaseYear", "referenceTurn", "referencePosition", "reason", "act", "aspect", "source"))
            if (properties.containsKey(field)) ordered.put(field, properties.get(field));
        if (ordered.size() != properties.size()) throw new IllegalStateException("Unordered classifier field");
        return Map.of("type", "object", "properties", ordered,
                "required", List.copyOf(ordered.keySet()), "additionalProperties", false);
    }

    /** Short verbatim suffixes uniquely identify a boundary; no semantic/route keyword rules. */
    static Map<String, Integer> boundaries(String current) {
        if (current == null || current.isBlank() || current.length() > 8000) throw ChatException.invalidResponse();
        var result = new LinkedHashMap<String, Integer>();
        for (int end = 1; end < current.length(); end++) {
            char previous = current.charAt(end - 1);
            if (Character.isWhitespace(previous) || Character.isLowSurrogate(current.charAt(end))) continue;
            if (!Character.isWhitespace(current.charAt(end)) && ".!?;。！？；".indexOf(previous) < 0) continue;
            if (current.substring(end).isBlank()) continue;
            int start = end;
            // Prefer a whole whitespace-delimited word; extend left only when it is repeated.
            while (start > 0 && !Character.isWhitespace(current.charAt(start - 1))) start--;
            // The provider rejects raw double quotes inside strict enum string literals.
            // Keep a verbatim suffix after the last quote, never replace characters in the user's text.
            int quote = current.lastIndexOf('"', end - 1);
            if (quote >= start) start = quote + 1;
            if (start == end) continue;
            while (start >= 0 && end - start <= 100) {
                String anchor = current.substring(start, end);
                if (anchor.indexOf('"') >= 0) break;
                if (!anchor.isBlank() && current.indexOf(anchor) == start && current.lastIndexOf(anchor) == start) {
                    result.put(anchor, end); break;
                }
                if (start == 0) break;
                start = current.offsetByCodePoints(start, -1);
            }
            // Keep the dynamic enum bounded. Long single requests are still supported.
            if (result.size() > 128) return Map.of();
        }
        return result;
    }

    public static Map<String, Object> splitSchema(String current) {
        var options = new ArrayList<Object>(); options.add(null); options.addAll(boundaries(current).keySet());
        return Map.of("type", List.of("string", "null"), "enum", options);
    }

    private enum Composition { SINGLE, COMPARISON, INDEPENDENT }

    /** Couple operation count/type, comparison and boundary; root-level anyOf is unsupported. */
    public static Map<String, Object> compositionSchema(String current) {
        return compositionSchema(current, false);
    }

    static boolean hasChoices(List<AiMessage> context) {
        return context.size() >= 2 && com.example.recommend.chat.service.CatalogDetails
                .offersChoices(context.get(context.size() - 2));
    }

    static Map<String, Object> compositionSchema(String current, boolean choices) {
        var variants = new ArrayList<Map<String, Object>>();
        var anchors = List.copyOf(boundaries(current).keySet());
        for (var composition : Composition.values()) {
            boolean comparison = composition == Composition.COMPARISON;
            boolean independent = composition == Composition.INDEPENDENT;
            if (independent && anchors.isEmpty()) continue;
            int count = composition == Composition.SINGLE ? 1 : 2;
            var fields = new LinkedHashMap<String, Object>();
            fields.put("requests", Map.of("type", "array", "minItems", count, "maxItems", count,
                    "items", comparison ? Map.of("anyOf", Arrays.stream(Locator.values()).map(ClassifierPlan::detailOperationSchema).toList()) : operationSchema(independent, choices)));
            fields.put("comparison", Map.of("type", "boolean", "enum", List.of(comparison)));
            fields.put("splitAfter", independent ? Map.of("type", "string", "enum", anchors) : Map.of("type", "null"));
            fields.put("presentation", composition == Composition.SINGLE ? singlePresentationSchema() : Map.of("type", "null"));
            variants.add(Map.of("type", "object", "properties", fields,
                    "required", List.copyOf(fields.keySet()), "additionalProperties", false));
        }
        return Map.of("anyOf", variants);
    }

    private static Map<String, Object> singlePresentationSchema() {
        var fields = new LinkedHashMap<String, Object>();
        fields.put("count", Map.of("type", "integer", "minimum", 1, "maximum", 3));
        fields.put("focus", Map.of("type", "string", "enum", Arrays.stream(ResponsePresentation.Focus.values()).map(Enum::name).toList()));
        fields.put("brief", Map.of("type", "boolean"));
        fields.put("spoilerFree", Map.of("type", "boolean"));
        fields.put("source", Map.of("type", "string", "minLength", 1, "maxLength", 160));
        return Map.of("anyOf", List.of(Map.of("type", "null"), Map.of("type", "object", "properties", fields,
                "required", List.copyOf(fields.keySet()), "additionalProperties", false)));
    }

    /** Strict current provider contract; translate structure only, never repair values or ignore fields. */
    public static ChatPlan parseProvider(String text, List<AiMessage> context) {
        return parseProvider(text, context, new Validation());
    }

    static ChatPlan parseProvider(String text, List<AiMessage> context, Validation validation) {
        return parseWrapped(text, context, true, validation);
    }

    /** Historical nested responses only. The live SDK must always use parseProvider instead. */
    public static ChatPlan parseRecorded(String text, List<AiMessage> context) {
        return parseWrapped(text, context, false, new Validation());
    }

    private static ChatPlan parseWrapped(String text, List<AiMessage> context, boolean live, Validation validation) {
        try {
            validation.check = Check.JSON;
            if (text == null || text.length() > 32000) throw ChatException.invalidResponse();
            var root = JSON.readTree(text);
            validation.check = Check.ENVELOPE;
            requireFields(root, root.has("presentation")?Set.of("composition", "constraints","presentation"):Set.of("composition", "constraints"));
            var composition = root.get("composition");
            boolean nestedPresentation = composition.has("presentation");
            requireFields(composition, nestedPresentation ? Set.of("requests", "comparison", "splitAfter", "presentation")
                    : Set.of("requests", "comparison", "splitAfter"));
            // Keep the historical top-level field readable, with only one source of presentation settings.
            if (nestedPresentation && root.has("presentation")) throw ChatException.invalidResponse();
            var presentationNode = (nestedPresentation ? composition : root).get("presentation");
            // Live recommendations must explicitly distinguish an empty plan from legacy lexical retrieval.
            validation.check = Check.MODE;
            for (var operation : composition.get("requests"))
                if (operation.has("route") && !"SELECT_RELEASE".equals(operation.get("route").asString())
                        && recommendation(ChatIntent.Route.valueOf(operation.get("route").asString()))
                        && live && !operation.has("mode")) throw ChatException.invalidResponse();
            var normalized = JSON.createObjectNode();
            normalized.set("requests", composition.get("requests"));
            normalized.set("comparison", composition.get("comparison"));
            normalized.set("splitAfter", composition.get("splitAfter"));
            normalized.set("constraints", root.get("constraints"));
            var plan = parse(normalized.toString(), context, validation, live);
            validation.check = Check.PRESENTATION;
            var presentation = presentationNode == null || presentationNode.isNull() ? null : ResponsePresentation.parse(presentationNode);
            if(presentation!=null)presentation.validate(context.get(context.size()-1).text());
            return new ChatPlan(plan.requests(),plan.comparison(),plan.constraints(),plan.clarification(),plan.recommendationMode(),plan.dialogue(),presentation,plan.trending());
        } catch (RuntimeException e) { throw ChatException.invalidResponse(); }
    }

    /** Flat compact representation retained for historical synthetic replays, not the live provider entry point. */
    public static ChatPlan parse(String text, String current) {
        return parse(text, List.of(new AiMessage(AiMessage.Role.USER, current)));
    }

    public static ChatPlan parse(String text, List<AiMessage> context) {
        return parse(text, context, new Validation(), false);
    }

    private static ChatPlan parse(String text, List<AiMessage> context, Validation validation, boolean live) {
        try {
            if (context == null || context.isEmpty() || context.get(context.size() - 1).role() != AiMessage.Role.USER)
                throw ChatException.invalidResponse();
            String current = context.get(context.size() - 1).text();
            if (text == null || text.length() > 32000) throw ChatException.invalidResponse();
            var root = JSON.readTree(text);
            validation.check = Check.STRUCTURE;
            requireFields(root, Set.of("requests", "comparison", "splitAfter", "constraints"));
            if (!root.get("requests").isArray() || !root.get("comparison").isBoolean()
                    || !root.get("constraints").isArray()) throw ChatException.invalidResponse();
            int count = root.get("requests").size();
            boolean comparison = root.get("comparison").asBoolean();
            var split = root.get("splitAfter");
            Integer boundary = null;
            validation.check = Check.SPLIT;
            if (count == 2 && !comparison) {
                if (!split.isString() || (boundary = boundaries(current).get(split.asString())) == null)
                    throw ChatException.invalidResponse();
            } else if (!split.isNull()) throw ChatException.invalidResponse();
            var operations = new ArrayList<ChatIntent>();
            var constraints = new ArrayList<RecommendationConstraint>();
            Clarification clarification = null;
            ChatPlan.RecommendationMode mode = null;
            DialogueReflection dialogue = null;
            TrendingDiscovery trending=null;
            for (var node : root.get("requests")) {
                validation.check = Check.OPERATION;
                if (!node.isObject() || !node.has("route") || !node.get("route").isString()) throw ChatException.invalidResponse();
                if ("SELECT_RELEASE".equals(node.get("route").asString())) {
                    if (!live || !hasChoices(context) || comparison || root.get("requests").size() != 1
                            || !root.get("constraints").isEmpty()) throw ChatException.invalidResponse();
                    requireFields(node, Set.of("route", "order", "source", "media", "mediaSource", "releaseYear"));
                    var source = node.get("source");
                    var year = node.get("releaseYear");
                    if (!source.isString() || source.asString().isBlank() || source.asString().length() > 160
                            || !current.contains(source.asString())
                            || !year.isNull() && (!year.isIntegralNumber() || !year.canConvertToInt()))
                        throw ChatException.invalidResponse();
                    var selection = new ChatIntent(ChatIntent.Route.DETAIL, ChatIntent.Media.valueOf(node.get("media").asString()),
                            null, null, year.isNull() ? null : year.asInt(), 1, 0, null,
                            ChatIntent.ReleaseOrder.valueOf(node.get("order").asString()));
                    validateDetail(selection, node.get("mediaSource"), current, validation);
                    operations.add(selection);
                    continue;
                }
                var route = ChatIntent.Route.valueOf(node.get("route").asString());
                boolean reasoned = route == ChatIntent.Route.CLARIFY && (node.has("reason") || node.has("source"));
                var recommendationFields = new HashSet<>(RECOMMENDATION);
                if (criteriaRoute(route) && node.has("mode")) {
                    recommendationFields.add("mode");
                    if (!node.get("mode").isString()) throw ChatException.invalidResponse();
                    mode = ChatPlan.RecommendationMode.valueOf(node.get("mode").asString());
                }
                requireFields(node, route==ChatIntent.Route.TRENDING ? Set.of("route","mode","media","mediaSource","window","windowSource","source")
                        : route == ChatIntent.Route.COLLECTION ? Set.of("route", "title")
                        : route == ChatIntent.Route.DISCUSS ? Set.of("route", "act", "aspect", "source")
                        : reasoned ? Set.of("route", "reason", "source") : route == ChatIntent.Route.DETAIL ? (live ? LIVE_DETAIL : DETAIL) : route == ChatIntent.Route.RATIONALE
                        ? REFERENCE : route.name().startsWith("LIST_") ? LIST : recommendation(route) ? recommendationFields : Set.of("route"));
                validation.check = Check.CLARIFICATION;
                if (reasoned) {
                    if (node.get("reason").isNull() || node.get("source").isNull()) {
                        if (!node.get("reason").isNull() || !node.get("source").isNull()) throw ChatException.invalidResponse();
                    } else {
                        var evidence = JSON.createObjectNode(); evidence.set("reason", node.get("reason")); evidence.set("source", node.get("source"));
                        clarification = Clarification.parse(evidence);
                        clarification.validate(current);
                    }
                }
                validation.check = Check.DIALOGUE;
                if (route == ChatIntent.Route.DISCUSS) {
                    var reflection = JSON.createObjectNode();
                    for (String field : List.of("act", "aspect", "source")) reflection.set(field, node.get(field));
                    dialogue = DialogueReflection.parse(reflection);
                    dialogue.validate(current);
                }
                validation.check = Check.TRENDING;
                if(route==ChatIntent.Route.TRENDING){
                    var request=JSON.createObjectNode();for(String field:List.of("window","windowSource","source"))request.set(field,node.get(field));
                    trending=TrendingDiscovery.parse(request);trending.validate(current);
                }
                var normalized = JSON.createObjectNode();
                for (String field : List.of("route", "media", "title", "contentId", "releaseYear", "referenceTurn", "referencePosition", "question"))
                    normalized.putNull(field);
                normalized.put("media", "ANY");
                for (var field : node.properties()) {
                    if (route == ChatIntent.Route.DISCUSS && Set.of("act", "aspect", "source").contains(field.getKey())) continue;
                    if (reasoned && (field.getKey().equals("reason") || field.getKey().equals("source"))) continue;
                    if (criteriaRoute(route) && Set.of("media", "mediaSource", "mode").contains(field.getKey())) continue;
                    if(route==ChatIntent.Route.TRENDING&&Set.of("window","windowSource","source").contains(field.getKey()))continue;
                    if (route == ChatIntent.Route.DETAIL && field.getKey().equals("mediaSource")) continue;
                    normalized.set(field.getKey(), field.getValue());
                }
                String question = boundary == null ? current : operations.isEmpty()
                        ? current.substring(0, boundary) : current.substring(boundary);
                if (boundary != null) normalized.put("question", question);
                if (criteriaRoute(route)) addMedia(node, question, context, constraints, validation);
                validation.check = Check.INTENT;
                var intent = ChatIntent.parse(normalized.toString());
                if (live && route == ChatIntent.Route.DETAIL) {
                    validateDetail(intent, node.get("mediaSource"), question, validation);
                    if (!comparison) intent = applyExplicitLabels(intent, question);
                }
                operations.add(intent);
            }
            for (var node : root.get("constraints")) {
                validation.check = "STUDIO".equals(node.path("kind").asString("")) ? Check.STUDIO : Check.CONSTRAINT;
                var constraint = RecommendationConstraint.parse(node);
                // One authoritative media slot per recommendation; no competing legacy field.
                if (constraint.kind() == RecommendationConstraint.Kind.MEDIA) throw ChatException.invalidResponse();
                constraints.add(constraint);
            }
            validation.check = Check.PLAN;
            var result = new ChatPlan(operations, comparison, constraints, clarification, mode, dialogue,null,trending);
            if (mode != null) {
                String question = operations.stream().filter(r -> criteriaRoute(r.route())).findFirst().orElseThrow().question();
                if (question == null) question = current;
                validation.check = Check.CONDITION_EVIDENCE;
                com.example.recommend.chat.service.RecommendationCriteria.from(constraints, context, question, mode);
            }
            return result;
        } catch (RuntimeException e) { throw ChatException.invalidResponse(); }
    }

    private static void addMedia(JsonNode node, String question, List<AiMessage> context,
            List<RecommendationConstraint> constraints, Validation validation) {
        validation.check = Check.MEDIA_PAIR;
        if (!node.get("media").isString()) throw ChatException.invalidResponse();
        var media = ChatIntent.Media.valueOf(node.get("media").asString());
        var source = node.get("mediaSource");
        if (media == ChatIntent.Media.ANY) {
            if (!source.isNull()) throw ChatException.invalidResponse();
            return;
        }
        if (!source.isString()) throw ChatException.invalidResponse();
        validation.check = Check.MEDIA_EVIDENCE;
        String quote = source.asString();
        var constraint = new RecommendationConstraint(RecommendationConstraint.Kind.MEDIA, media.name(), quote, List.of());
        // Only this operation or earlier USER text can support a carried media condition.
        boolean earlierUser = context.subList(0, context.size() - 1).stream()
                .anyMatch(m -> m.role() == AiMessage.Role.USER && m.text().contains(quote)
                        || m.recommendationConditions() != null && m.recommendationConditions().contains(constraint));
        if (!question.contains(quote) && !earlierUser) throw ChatException.invalidResponse();
        constraints.add(constraint);
    }

    // Only a leading format label directly attached to this locator is unambiguous.
    // Never scan free prose, other operands or the title itself for format keywords.
    private static final Pattern FORMAT_PREFIX = Pattern.compile(
            "(?iu)^\\s*(?:[0-9]{4}년\\s+)?(?:(영화|movie|film)|시리즈|드라마|TV(?:\\s*(?:시리즈|드라마|series|show))?)"
            + "(?:\\s+[\"'“‘「『〈《]?|[\"'“‘「『〈《])\\s*");

    private static final Pattern YEAR_PREFIX = Pattern.compile("^\\s*(1[89]\\d{2}|20\\d{2}|21\\d{2}|2200)년\\s+");
    private static final String OPEN = "\"'“‘「『〈《";
    private static final String CLOSE = "\"'”’」』〉》";

    private static ChatIntent applyExplicitLabels(ChatIntent intent, String question) {
        String title = intent.title();
        if (title == null) return intent;
        int opening = OPEN.indexOf(title.charAt(0));
        if (opening >= 0 && title.length() > 2 && title.endsWith(CLOSE.substring(opening, opening + 1))
                && question.contains(title) && title.indexOf(CLOSE.charAt(opening), 1) == title.length() - 1) {
            title = title.substring(1, title.length() - 1).strip();
        }
        if (title.equals(intent.title()) && question.stripLeading().regionMatches(true, 0, title, 0, title.length()))
            return intent;
        var media = intent.media();
        Integer year = intent.releaseYear();
        var prefix = FORMAT_PREFIX.matcher(question);
        boolean labeled = prefix.find() && question.regionMatches(true, prefix.end(), title, 0, title.length());
        if (labeled) media = prefix.group(1) == null ? ChatIntent.Media.TV : ChatIntent.Media.MOVIE;
        var date = YEAR_PREFIX.matcher(question);
        if (date.find() && (labeled || (date.end() < question.length() && OPEN.indexOf(question.charAt(date.end())) >= 0
                && question.regionMatches(true, date.end() + 1, title, 0, title.length()))))
            year = Integer.valueOf(date.group(1));
        return new ChatIntent(intent.route(), media, title, null, year, null, null, intent.question());
    }

    private static void validateDetail(ChatIntent intent, JsonNode source, String question, Validation validation) {
        // A title or ID cannot also supply a discriminator (e.g. a numeric film title).
        String outside = question;
        if (intent.title() != null)
            outside = question.replaceAll("(?iu)" + Pattern.quote(intent.title()), " ");
        else if (intent.contentId() != null)
            outside = question.replaceAll("(?iu)\\bID\\s*[:#]?\\s*" + intent.contentId() + "(?!\\d)", " ");
        validation.check = Check.MEDIA_EVIDENCE;
        if (intent.media() == ChatIntent.Media.ANY) {
            if (!source.isNull()) throw ChatException.invalidResponse();
        } else if (!source.isString() || source.asString().isBlank() || source.asString().length() > 100
                || !outside.contains(source.asString())) throw ChatException.invalidResponse();
        validation.check = Check.INTENT;
        if (intent.releaseYear() != null && !Pattern.compile("(?<!\\d)" + intent.releaseYear() + "(?!\\d)")
                .matcher(outside).find()) throw ChatException.invalidResponse();
    }

    private static void requireFields(JsonNode node, Set<String> fields) {
        if (!node.isObject() || node.size() != fields.size() || fields.stream().anyMatch(f -> !node.has(f)))
            throw ChatException.invalidResponse();
    }
}
