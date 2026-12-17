package com.example.recommend.chat.service;

import com.example.recommend.chat.client.*;
import com.example.recommend.domain.Content;
import com.example.recommend.repository.ContentRepository;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.data.jpa.test.autoconfigure.DataJpaTest;
import org.springframework.context.annotation.Import;
import java.util.List;
import java.util.Set;
import java.time.LocalDate;
import static com.example.recommend.chat.client.RecommendationConstraint.Kind.*;
import static org.junit.jupiter.api.Assertions.*;

@DataJpaTest(showSql = false, properties = {"spring.jpa.hibernate.ddl-auto=create-drop",
        "spring.jpa.database-platform=org.hibernate.dialect.H2Dialect"})
@Import(CatalogRetriever.class)
class CatalogRetrieverTest {
    @Autowired CatalogRetriever retriever;
    @Autowired ContentRepository contents;
    @Autowired jakarta.persistence.EntityManager em;

    @Test void fixedPersonalRotationAcrossTwelveTurns() {
        var pool = new java.util.HashSet<Long>();
        for (int i=0; i<12; i++)
            pool.add(timed("기록"+i,"MOVIE",i%2==0?"Drama":"Comedy",2020,85,null,"도시 생활",10-i*.2).getId());
        timed("장편","MOVIE","Drama",2020,120,null,"도시 생활",10);
        var max = new RecommendationConstraint(MINUTES_MAX,"90","90분 이하",List.of());
        var criteria = new RecommendationCriteria(List.of(max),Set.of(),Set.of(),false,ChatPlan.RecommendationMode.NEW);
        var question = new AiMessage(AiMessage.Role.USER,"90분 이하 영화 추천");
        var coverage = new java.util.ArrayList<Integer>();
        for (String profile : List.of("empty","balanced","drama","negative")) {
            var taste = new ChatTaste(switch(profile) {
                case "balanced" -> java.util.Map.of("drama",3,"코미디",3);
                case "drama" -> java.util.Map.of("drama",3,"코미디",2);
                case "negative" -> java.util.Map.of("코미디",-3);
                default -> java.util.Map.of();
            });
            boolean mixed = profile.equals("empty") || profile.equals("balanced");
            var context = new java.util.ArrayList<AiMessage>();
            var seen = new java.util.HashSet<Long>();
            var previous = List.<Long>of();
            int repeats = 0, diverse = 0;
            var recent = new java.util.ArrayDeque<List<Long>>();
            for (int turn=0; turn<12; turn++) {
                context.add(question);
                var rows = retriever.retrievePersonalized(7,context,taste,criteria);
                assertEquals(pool, new java.util.HashSet<>(rows.stream().map(CatalogCandidate::id).toList()));
                var top = rows.subList(0,3);
                var ids = top.stream().map(CatalogCandidate::id).toList();
                assertEquals(3,Set.copyOf(ids).size());
                assertTrue(java.util.Collections.disjoint(previous,ids));
                assertTrue(top.stream().allMatch(criteria::matches));
                if (!mixed) assertTrue(top.stream().allMatch(w -> w.genres().equals("Drama")));
                if (top.stream().map(CatalogCandidate::genres).distinct().count()==2) diverse++;
                for (long id : ids) if (recent.stream().anyMatch(s -> s.contains(id))) repeats++;
                recent.add(ids);
                if (recent.size()>3) recent.remove();
                seen.addAll(ids);
                previous = ids;
                context.add(new AiMessage(AiMessage.Role.ASSISTANT,"추천",ids));
            }
            System.out.printf("rotation %s coverage=%d repeats=%d diverse=%d%n",profile,seen.size(),repeats,diverse);
            coverage.add(seen.size());
            if (mixed) {
                assertTrue(diverse>=10);
                assertTrue(repeats<=6);
            } else assertEquals(30,repeats);
        }
        assertEquals(List.of(12,12,6,6),coverage);
    }

    @Test void lateRequiredEvidenceSurvivesTheSameSqlPoolAndDetailProjectionWithoutFilterRelaxation() {
        String raw="평범한 소개다. ".repeat(70)+"요리사가 식당을 준비한다.";
        var wanted=contents.saveAndFlush(Content.builder().title("별도 작품").type("MOVIE").genres("Drama").overview(raw)
                .releaseDate(LocalDate.of(2020,1,1)).runtimeMinutes(85).build());
        contents.saveAndFlush(Content.builder().title("긴 작품").type("MOVIE").genres("Drama").overview(raw)
                .releaseDate(LocalDate.of(2020,1,1)).runtimeMinutes(150).build());
        var topic=new RecommendationConstraint(TOPIC,"요리","요리",List.of("요리"));
        var max=new RecommendationConstraint(MINUTES_MAX,"90","90분 이하",List.of());
        var requested=new RecommendationCriteria(List.of(topic,max),Set.of(),Set.of(),false,ChatPlan.RecommendationMode.NEW);
        assertFalse(requested.matches(CatalogCandidate.from(wanted)));
        assertEquals(1L,em.createQuery("select count(c) from Content c where c.overview like '%요리%' and c.runtimeMinutes<=90",Long.class).getSingleResult());
        assertEquals(0L,em.createQuery("select count(c) from Content c where substring(c.overview,1,400) like '%요리%' and c.runtimeMinutes<=90",Long.class).getSingleResult());
        var found=retriever.retrieve(List.of(new AiMessage(AiMessage.Role.USER,"90분 이하 요리 추천")),requested);
        assertEquals(List.of(wanted.getId()),found.stream().map(CatalogCandidate::id).toList());assertTrue(raw.contains(found.get(0).overview()));
        assertTrue(found.get(0).overview().contains("요리사가 식당을 준비한다."));assertTrue(found.size()<=CatalogRetriever.MAX_CANDIDATES);
        assertEquals(found.get(0),retriever.detail(wanted.getId(),requested).orElseThrow());
        assertFalse(retriever.detail(wanted.getId()).orElseThrow().overview().contains("요리"));
    }

    private List<Content> diversitySlate(){
        return List.of(timed("우주 모험1","MOVIE","Action",2020,85,null,"은하 영웅들의 전투",10),
                timed("우주 모험2","MOVIE","Action",2020,85,null,"은하 영웅들의 전투",9),
                timed("우주 모험3","MOVIE","Action",2020,85,null,"은하 영웅들의 전투",8),
                timed("웃음 선물","MOVIE","Comedy",2020,85,null,"이웃들의 즐거운 일상",7),
                timed("작은 가족","MOVIE","Family",2020,85,null,"부모와 아이들의 성장",6),
                timed("자연 관찰","MOVIE","Documentary",2020,85,null,"야생 동물의 생태",5));
    }
    @Test void equalRelevanceSqlPoolIsDiversifiedWithinTheOriginalTwelveCandidateCap(){
        var slate=diversitySlate();var criteria=new RecommendationCriteria(List.of(c(MEDIA,"MOVIE")),Set.of(),Set.of(),false,ChatPlan.RecommendationMode.NEW);
        var baseline=em.createQuery("select c from Content c where c.type='MOVIE' order by c.rating desc,c.id asc",Content.class).setMaxResults(12).getResultList();
        assertEquals(List.of(slate.get(0),slate.get(1),slate.get(2)),baseline.subList(0,3));
        var result=retriever.retrieve(List.of(new AiMessage(AiMessage.Role.USER,"영화 추천")),criteria);
        assertEquals(List.of(slate.get(0).getId(),slate.get(3).getId(),slate.get(4).getId()),result.subList(0,3).stream().map(CatalogCandidate::id).toList());
        assertEquals(3,result.subList(0,3).stream().map(CatalogCandidate::genres).distinct().count());assertEquals(6,result.size());
    }
    @Test void publicRecentSlotsAndExplicitExcludeOrOnlyLastScopesStaySeparate(){
        var slate=diversitySlate();var recent=slate.subList(0,3).stream().map(Content::getId).toList();
        var context=List.of(new AiMessage(AiMessage.Role.USER,"영화 추천"),new AiMessage(AiMessage.Role.ASSISTANT,"public slots",recent),new AiMessage(AiMessage.Role.USER,"새 영화 추천"));
        var criteria=new RecommendationCriteria(List.of(c(MEDIA,"MOVIE")),Set.of(),Set.of(),false,ChatPlan.RecommendationMode.NEW);
        assertTrue(retriever.retrieve(context,criteria).subList(0,3).stream().noneMatch(c->recent.contains(c.id())));
        var personal=List.of(new AiMessage(AiMessage.Role.USER,"우주 TV 추천"),context.get(1),
                new AiMessage(AiMessage.Role.USER,"내 취향 영화 추천"));
        var ranked=retriever.retrievePersonalized(7,personal,new ChatTaste(java.util.Map.of()));
        assertEquals(6,ranked.size());
        assertTrue(ranked.subList(0,3).stream().noneMatch(c->recent.contains(c.id())));
        var excluded=new RecommendationCriteria(List.of(c(MEDIA,"MOVIE")),Set.of(),Set.copyOf(recent),false);
        assertTrue(retriever.retrieve(context,excluded).stream().noneMatch(c->recent.contains(c.id())));
        var only=new RecommendationCriteria(List.of(c(MEDIA,"MOVIE")),Set.copyOf(recent),Set.of(),false);
        assertEquals(recent,retriever.retrieve(context,only).stream().map(CatalogCandidate::id).toList());
        assertEquals(slate.get(0).getId(),retriever.retrieve(List.of(new AiMessage(AiMessage.Role.USER,"새 영화 추천")),criteria).get(0).id());
    }
    @Test void strongestSingleGenreCompetesWithStackedMatchesWithoutPromotingWeakerScores(){
        var both=save("두 장르","MOVIE","Comedy,Drama","가족 이야기",9);
        var comedy=save("웃음","MOVIE","Comedy","학교 이야기",6);
        var drama=save("일상","MOVIE","Drama","이웃 이야기",10);
        var penalized=save("긴장","MOVIE","Comedy,Horror","밤 이야기",10);
        var taste=new ChatTaste(java.util.Map.of("코미디",3,"drama",2,"공포",-3));
        var question=new AiMessage(AiMessage.Role.USER,"내 취향 영화 추천");
        var previous=new AiMessage(AiMessage.Role.ASSISTANT,"public slots",List.of(both.getId()));
        assertEquals(both.getId(),retriever.retrievePersonalized(7,List.of(question),taste).get(0).id());
        var next=retriever.retrievePersonalized(7,List.of(question,previous,question),taste);
        assertEquals(List.of(comedy.getId(),both.getId(),drama.getId(),penalized.getId()),
                next.stream().map(CatalogCandidate::id).toList());
        assertTrue(taste.reason(both.getGenres()).contains("장르 점수 5"));
    }

    @Test void sqlRelevanceAndTasteScoresRemainAheadOfDiversity(){
        var first=save("코미디 모험1","MOVIE","Drama","우주 이야기",10);
        var second=save("코미디 모험2","MOVIE","Drama","우주 이야기",9);
        save("새 웃음","MOVIE","Comedy","이웃의 하루",8);
        assertEquals(List.of(first.getId(),second.getId()),find(c(MOOD,"cheerful","코미디")).subList(0,2).stream().map(CatalogCandidate::id).toList());
        var criteria=new RecommendationCriteria(List.of(c(MEDIA,"MOVIE")),Set.of(),Set.of(),false,ChatPlan.RecommendationMode.NEW);
        assertEquals(List.of(first.getId(),second.getId()),retriever.retrievePersonalized(7,List.of(new AiMessage(AiMessage.Role.USER,"영화 추천")),
                new ChatTaste(java.util.Map.of("drama",2,"comedy",1)),criteria).subList(0,2).stream().map(CatalogCandidate::id).toList());
    }

    @Test void rewrittenOptionalHintsRecoverLowRatedCandidateOutsideLiteralTopTwelve(){
        for(int i=0;i<14;i++)timed("고평점 배경"+i,"MOVIE","Action",2020,85,null,"모험 이야기",10);
        var wanted=timed("작은 웃음","MOVIE","Comedy",2020,85,null,"일상을 담은 이야기",1);
        var original=List.of(new RecommendationConstraint(MOOD,"undemanding","감정 소모 적은",List.of("코미디를")),
                new RecommendationConstraint(MEDIA,"MOVIE","영화",List.of()),new RecommendationConstraint(MINUTES_MAX,"90","90분 이하",List.of()));
        // Fixed pre-rewrite score with the original literal term; same public catalog and cap.
        var baseline=em.createQuery("""
                select c from Content c where c.type='MOVIE' and c.runtimeMinutes<=90
                order by case when lower(c.title) like :term then 6 when lower(c.genres) like :term then 3
                when lower(c.overview) like :term then 1 else 0 end desc, c.rating desc, c.viewCount desc, c.id asc
                """,Content.class).setParameter("term","%코미디를%").setMaxResults(12).getResultList();
        assertEquals(12,baseline.size());assertTrue(baseline.stream().noneMatch(c->c.getId().equals(wanted.getId())));
        var found=retriever.retrieve(List.of(new AiMessage(AiMessage.Role.USER,"감정 소모 적은 영화 90분 이하")),
                new RecommendationCriteria(original,Set.of(),Set.of(),false,ChatPlan.RecommendationMode.NEW));
        assertEquals(12,found.size());assertEquals(wanted.getId(),found.get(0).id());
    }
    @Test void synonymCountCannotOutvoteOneTitleMatch(){
        var title=save("코미디 선물","MOVIE","Drama","",1);
        save("반복 단어","MOVIE","Comedy","코미디 comedy funny laugh",10);
        assertEquals(title.getId(),find(c(MOOD,"light","코미디","comedy","funny","laugh")).get(0).id());
    }
    @Test void optionalExpansionNeverRelaxesHardTypeRuntimeGenreOrRequiredTopic(){
        var wanted=timed("주방 이야기","MOVIE","Comedy",2020,85,null,"요리 수업의 하루",1);
        timed("긴 주방","MOVIE","Comedy",2020,120,null,"요리 수업",10);
        timed("무서운 주방","MOVIE","Comedy,Horror",2020,85,null,"요리 수업",10);
        timed("주방 시리즈","TV","Comedy",2020,null,20,"요리 수업",10);
        timed("다른 주제","MOVIE","Comedy",2020,85,null,"운전 이야기",10);
        var found=find(c(MOOD,"light","코미디를"),c(MEDIA,"MOVIE"),c(MINUTES_MAX,"90"),c(GENRE_EXCLUDE,"horror"),c(TOPIC,"cooking","요리"));
        assertEquals(List.of(wanted.getId()),found.stream().map(CatalogCandidate::id).toList());
        assertTrue(find(c(MOOD,"light","코미디를"),c(TOPIC,"cooking","요리를")).isEmpty());
    }
    @Test void rewrittenHintsKeepSqlWildcardCharactersLiteral(){
        for(int i=0;i<14;i++)save("배경"+i,"MOVIE","Drama","일반 이야기",10);
        var literal=save("표시 %_ 기호","MOVIE","Drama","공개 합성 자료",1);
        assertEquals(literal.getId(),find(c(MOOD,"symbol","%_")).get(0).id());
    }

    Content save(String title, String type, String genres, String overview, double rating) {
        return contents.saveAndFlush(Content.builder().title(title).type(type).genres(genres).overview(overview)
                .rating(rating).build());
    }
    List<CatalogCandidate> find(String text) {
        return retriever.retrieve(List.of(new AiMessage(AiMessage.Role.USER, text)));
    }
    RecommendationConstraint c(RecommendationConstraint.Kind kind, String value, String... terms) {
        return new RecommendationConstraint(kind, value, "요청", List.of(terms));
    }
    List<CatalogCandidate> find(RecommendationConstraint... constraints) {
        return retriever.retrieve(List.of(new AiMessage(AiMessage.Role.USER, "자연어 요청")),
                new RecommendationCriteria(List.of(constraints), Set.of(), Set.of(), false));
    }

    @Test void koreanGenreFindsEnglishCatalogAndEnforcesMovieType() {
        var movie = save("우주 탐험", "MOVIE", "Science Fiction", "space", 7);
        save("우주 시리즈", "TV", "Science Fiction", "space", 10);
        save("코미디", "MOVIE", "Comedy", "funny", 9);
        assertEquals(List.of(movie.getId()), find("SF 영화를 추천해줘").stream().map(CatalogCandidate::id).toList());
    }

    @Test void titleMatchOutranksOverviewAndMissingTermsDoNotFallBackToUnrelatedTitles() {
        var exact = save("우주", "MOVIE", "", "", 1);
        save("다른 제목", "MOVIE", "", "우주", 10);
        assertEquals(exact.getId(), find("우주 영화 추천").get(0).id());
        assertTrue(find("없는제목xyz 영화 추천").isEmpty());
        assertTrue(find("xyz' OR 1=1 --").isEmpty());
    }

    @Test void boundsCandidateCountAndEveryProviderFieldWithDeterministicOrder() {
        for (int i = 0; i < 15; i++) save("작품" + i, "MOVIE", null, "🎬".repeat(1000), i);
        var found = find("영화 추천");
        assertEquals(12, found.size());
        assertEquals("작품14", found.get(0).title());
        assertEquals(400, found.get(0).overview().codePointCount(0, found.get(0).overview().length()));
        assertEquals("", found.get(0).genres());
    }

    @Test void followUpUsesOnlyRecentUserQuestionAndExplicitNewGenreReplacesOldGenre() {
        var thriller = save("긴장", "MOVIE", "Thriller", "", 8);
        var comedy = save("웃음", "MOVIE", "Comedy", "", 7);
        var context = List.of(new AiMessage(AiMessage.Role.USER, "스릴러 영화 추천"),
                new AiMessage(AiMessage.Role.ASSISTANT, "코미디"), new AiMessage(AiMessage.Role.USER, "다른 것 추천해줘"));
        assertEquals(List.of(thriller.getId()), retriever.retrieve(context).stream().map(CatalogCandidate::id).toList());
        var changed = List.of(context.get(0), context.get(1), new AiMessage(AiMessage.Role.USER, "코미디 영화 추천"));
        assertEquals(List.of(comedy.getId()), retriever.retrieve(changed).stream().map(CatalogCandidate::id).toList());
    }

    @Test void winterRequestRequiresVisibleSeasonalEvidenceInsteadOfNoisyRequestWords() {
        save("그림 수업", "TV", "Family", "편안한 목소리로 그림을 소개하며 보면 즐거운 수업", 10);
        save("가족 놀이", "TV", "Family", "따뜻하고 편안한 일상을 소개한다", 10);
        save("추적", "MOVIE", "Thriller", "눈앞의 단서를 따라 눈물을 흘린다", 9);
        save("긴 이야기", "MOVIE", "Drama", "가".repeat(400) + "겨울", 9);
        var winter = save("하얀 마을", "MOVIE", "Drama", "눈 덮인 마을에서 겨울을 보내는 가족", 1);
        var christmas = save("명절 이야기", "TV", "Family", "크리스마스를 준비하는 가족", 2);
        for (String question : List.of("겨울에 보면 좋을 작품 소개 해줘", "겨울엔 추천해줘", "겨울철 작품 추천", "winter recommendations")) {
            assertEquals(java.util.Set.of(winter.getId(), christmas.getId()),
                    retriever.retrieve(List.of(new AiMessage(AiMessage.Role.USER, question)),
                            new RecommendationCriteria(List.of(c(SETTING, "winter", "겨울", "크리스마스", "설경", "눈보라")), Set.of(), Set.of(), false))
                            .stream().map(CatalogCandidate::id).collect(java.util.stream.Collectors.toSet()), question);
        }
        assertTrue(find(c(SETTING, "winter", "겨울"), c(GENRE_ALL, "thriller"), c(MEDIA, "MOVIE")).isEmpty());
    }

    @Test void winterCannotBeRelaxedByGenericFollowupOrMovieTypeChange() {
        var movie = save("설경", "MOVIE", "Drama", "겨울 이야기", 2);
        var tv = save("성탄절", "TV", "Drama", "크리스마스 이야기", 1);
        save("다른 영화", "MOVIE", "Drama", "편안한 이야기", 10);
        var previous = new AiMessage(AiMessage.Role.USER, "겨울 시리즈 추천");
        assertEquals(List.of(tv.getId()), retriever.retrieve(List.of(previous,
                new AiMessage(AiMessage.Role.USER, "다른거 추천")), new RecommendationCriteria(List.of(c(SETTING, "winter", "겨울", "크리스마스"),
                        c(MEDIA, "TV")), Set.of(), Set.of(), false)).stream().map(CatalogCandidate::id).toList());
        assertEquals(List.of(movie.getId()), retriever.retrieve(List.of(previous,
                new AiMessage(AiMessage.Role.USER, "다른 영화 추천")), new RecommendationCriteria(List.of(c(SETTING, "winter", "겨울", "크리스마스"),
                        c(MEDIA, "MOVIE")), Set.of(), Set.of(), false)).stream().map(CatalogCandidate::id).toList());
    }

    Content timed(String title, String type, String genres, int year, Integer movie, Integer episode, String overview, double rating) {
        var work = Content.builder().title(title).type(type).genres(genres).releaseDate(LocalDate.of(year, 1, 1))
                .runtimeMinutes(movie).episodeRuntimeMinutes(episode).overview(overview).rating(rating).build();
        return contents.saveAndFlush(work);
    }

    @Test void combinedNumericGenreExclusionAndMoodCriteriaKeepEveryHardFilter() {
        var match = timed("우정", "MOVIE", "comedy,drama", 2015, 90, null, "유쾌한 친구들의 도전과 희망", 1);
        timed("공포", "MOVIE", "comedy,horror", 2020, 80, null, "유쾌한 친구", 10);
        timed("장편", "MOVIE", "comedy", 2020, 121, null, "유쾌한 친구", 10);
        timed("미등록", "MOVIE", "comedy", 2020, null, null, "유쾌한 친구", 10);
        timed("옛날", "MOVIE", "comedy", 1990, 90, null, "유쾌한 친구", 10);
        timed("시리즈", "TV", "comedy", 2020, 90, 30, "유쾌한 친구", 10);
        assertEquals(List.of(match.getId()), find(c(MEDIA, "MOVIE"), c(GENRE_ALL, "comedy"), c(GENRE_EXCLUDE, "horror"),
                c(YEAR_MIN, "2000"), c(MINUTES_MAX, "120"), c(MOOD, "uplifting", "유쾌", "희망")).stream().map(CatalogCandidate::id).toList());
    }

    @Test void durationBoundariesAndEpisodeRuntimeNeverUseUnknownZeroOrMovieRuntimeAsEpisodeData() {
        var shortMovie = timed("단편", "MOVIE", "drama", 2020, 119, null, "이야기", 1);
        timed("두 시간", "MOVIE", "drama", 2020, 120, null, "이야기", 10);
        timed("오류", "MOVIE", "drama", 2020, 0, null, "이야기", 10);
        var episode = timed("짧은 회차", "TV", "drama", 2020, null, 20, "이야기", 2);
        timed("영화 길이만 있는 TV", "TV", "drama", 2020, 10, null, "이야기", 10);
        assertEquals(List.of(shortMovie.getId()), find(c(MINUTES_MAX, "119")).stream().map(CatalogCandidate::id).toList());
        assertEquals(List.of(episode.getId()), find(c(EPISODE_MINUTES_MAX, "20")).stream().map(CatalogCandidate::id).toList());
        assertEquals(List.of(episode.getId()), find(c(ORDER, "SHORTER_EPISODE")).stream().map(CatalogCandidate::id).toList());
    }

    @Test void settingsAreDynamicAndSubjectiveTermsRankWithoutPretendingToBeHardFacts() {
        var summer = timed("바다 여행", "MOVIE", "drama", 2020, 90, null, "여름 해변에서 친구들과 유쾌한 모험", 1);
        var winter = timed("눈 마을", "MOVIE", "drama", 2020, 90, null, "겨울의 쓸쓸한 이별", 10);
        assertEquals(List.of(summer.getId()), find(c(SETTING, "summer", "여름", "해변")).stream().map(CatalogCandidate::id).toList());
        var mood = find(c(MOOD, "cheerful", "유쾌", "모험"));
        assertEquals(List.of(summer.getId(), winter.getId()), mood.stream().map(CatalogCandidate::id).toList());
        assertTrue(find(c(SETTING, "literal SQL metacharacters", "100%_literal")).isEmpty());
    }

    @Test void genreAlternativesAndTrustedReferenceFilteringApplyBeforeTheCandidateLimit() {
        var a = save("웃음", "MOVIE", "comedy", "", 1);
        var b = save("사랑", "MOVIE", "romance", "", 2);
        save("혼합 공포", "MOVIE", "comedy,horror", "", 10);
        assertEquals(Set.of(a.getId(), b.getId()), find(c(GENRE_ANY, "comedy"), c(GENRE_ANY, "romance"), c(GENRE_EXCLUDE, "horror"))
                .stream().map(CatalogCandidate::id).collect(java.util.stream.Collectors.toSet()));
        var criteria = new RecommendationCriteria(List.of(c(REFERENCE, "EXCLUDE_RECENT")), Set.of(), Set.of(b.getId()), false);
        assertFalse(retriever.retrieve(List.of(new AiMessage(AiMessage.Role.USER, "다른 작품")), criteria).stream().anyMatch(w -> w.id() == b.getId()));
        criteria = new RecommendationCriteria(List.of(c(REFERENCE, "ONLY_LAST")), Set.of(a.getId()), Set.of(), false);
        assertEquals(List.of(a.getId()), retriever.retrieve(List.of(new AiMessage(AiMessage.Role.USER, "그중")), criteria).stream().map(CatalogCandidate::id).toList());
    }
}
