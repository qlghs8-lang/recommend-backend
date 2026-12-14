package com.example.recommend.chat.service;

import com.example.recommend.chat.tmdb.*;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.*;
import org.springframework.web.server.ResponseStatusException;
import org.springframework.http.HttpStatus;
import javax.sql.DataSource;
import java.time.*;
import java.util.*;

/** Operator-only bounded catalog/cache inspection. No provider calls, field writes or conversation access. */
@Service
public class CatalogCoverageService {
    public enum Field { TYPE, TITLE, OVERVIEW, GENRES, RELEASE_DATE, MOVIE_RUNTIME, EPISODE_RUNTIME, CAST, DIRECTORS, CREATORS }
    public enum State { AVAILABLE, MISSING, INVALID, PARTIAL, NOT_STORED, NOT_APPLICABLE, UNKNOWN }
    public record Priority(Field field,long localGaps,long freshCacheAvailable,long freshCachePartial,long unresolved){}
    public record CacheWindow(Instant oldestCollectedAt,Instant newestCollectedAt){}
    public record ImportWindow(long known,long unknown,Instant oldestImportedAt,Instant newestImportedAt){}
    public record Report(int version,String scope,Instant checkedAt,int inspected,long afterId,int limit,boolean hasMore,Long nextAfterId,
            String catalogFreshness,Map<String,Long> mediaTypes,Map<Field,Map<State,Long>> catalogFields,Map<Field,Map<State,Long>> cacheFields,
            Map<TmdbSourceRepository.MappingState,Long> mappings,Map<TmdbCatalogTool.CacheState,Long> caches,CacheWindow cacheWindow,ImportWindow importWindow,List<Priority> priorities){}
    private record Row(long id,String type,String title,String overview,String genres,LocalDate date,Integer runtime,Integer episode){}
    private final JdbcTemplate jdbc;
    private final TmdbSourceRepository sources;
    private final TmdbCatalogTool tool;
    public CatalogCoverageService(DataSource source,TmdbSourceRepository sources,TmdbCatalogTool tool){
        jdbc=new JdbcTemplate(source);jdbc.setQueryTimeout(2);jdbc.setMaxRows(101);this.sources=sources;this.tool=tool;
    }
    public static void validate(long afterId,int limit){
        if(afterId<0||limit<1||limit>100)throw new ResponseStatusException(HttpStatus.BAD_REQUEST,"Coverage requires afterId>=0 and limit 1..100");
    }
    @Transactional(readOnly=true,isolation=Isolation.REPEATABLE_READ,timeout=8)
    public Report inspect(long afterId,int limit){
        validate(afterId,limit);long started=System.nanoTime();Instant checked=Instant.now();List<Row> page;
        try{
            page=jdbc.query("""
                    SELECT id,type,SUBSTRING(title,1,201) AS title,SUBSTRING(overview,1,401) AS overview,
                           SUBSTRING(genres,1,201) AS genres,release_date,runtime_minutes,episode_runtime_minutes
                    FROM contents WHERE id>? ORDER BY id ASC LIMIT ?
                    """,(rs,index)->{var date=rs.getDate("release_date");return new Row(rs.getLong("id"),rs.getString("type"),rs.getString("title"),
                        rs.getString("overview"),rs.getString("genres"),date==null?null:date.toLocalDate(),rs.getObject("runtime_minutes",Integer.class),rs.getObject("episode_runtime_minutes",Integer.class));},afterId,limit+1);
        }catch(org.springframework.dao.DataAccessException e){throw new ResponseStatusException(HttpStatus.SERVICE_UNAVAILABLE,"Catalog coverage could not be inspected");}
        boolean more=page.size()>limit;var rows=page.stream().limit(limit).toList();
        var mappings=sources.inspectMappings(rows.stream().map(Row::id).toList());deadline(started);
        var local=counts();var remote=counts();var mappingCounts=zeros(TmdbSourceRepository.MappingState.class);var cacheCounts=zeros(TmdbCatalogTool.CacheState.class);
        var types=new LinkedHashMap<String,Long>(Map.of("MOVIE",0L,"TV",0L,"OTHER",0L));
        var ready=zeros(Field.class);var partial=zeros(Field.class);Instant oldest=null,newest=null,oldestImport=null,newestImport=null;long importKnown=0;
        for(var row:rows){
            deadline(started);types.merge(media(row.type())?row.type():"OTHER",1L,Long::sum);
            var mapping=mappings.get(row.id());mappingCounts.merge(mapping.state(),1L,Long::sum);
            if(mapping.importedAt()!=null){importKnown++;if(oldestImport==null||mapping.importedAt().isBefore(oldestImport))oldestImport=mapping.importedAt();if(newestImport==null||mapping.importedAt().isAfter(newestImport))newestImport=mapping.importedAt();}
            var inspected=new TmdbCatalogTool.CacheInspection(TmdbCatalogTool.CacheState.NOT_CHECKED,null);
            if(mapping.state()==TmdbSourceRepository.MappingState.FOUND){
                var m=mapping.mapping();
                if(m.contentId()==row.id()&&m.media().name().equals(row.type())&&Objects.equals(m.title(),row.title())&&Objects.equals(m.releaseDate(),row.date()))inspected=tool.inspectCached(m);
                else inspected=new TmdbCatalogTool.CacheInspection(TmdbCatalogTool.CacheState.IDENTITY_UNVERIFIED,null);
            }
            cacheCounts.merge(inspected.state(),1L,Long::sum);var data=inspected.state()==TmdbCatalogTool.CacheState.FRESH?inspected.metadata():null;
            if(data!=null){Instant time=data.fetchedAt();if(oldest==null||time.isBefore(oldest))oldest=time;if(newest==null||time.isAfter(newest))newest=time;}
            for(var field:Field.values()){
                var localState=local(row,field);var cacheState=remote(row.type(),data,field);
                local.get(field).merge(localState,1L,Long::sum);remote.get(field).merge(cacheState,1L,Long::sum);
                if(gap(localState)){if(cacheState==State.AVAILABLE)ready.merge(field,1L,Long::sum);if(cacheState==State.PARTIAL)partial.merge(field,1L,Long::sum);}
            }
        }
        var priorities=new ArrayList<Priority>();
        for(var field:Field.values()){
            long gaps=local.get(field).entrySet().stream().filter(e->gap(e.getKey())).mapToLong(Map.Entry::getValue).sum();
            if(gaps>0)priorities.add(new Priority(field,gaps,ready.get(field),partial.get(field),gaps-ready.get(field)-partial.get(field)));
        }
        priorities.sort(Comparator.comparingLong(Priority::localGaps).reversed().thenComparing(Priority::field));deadline(started);
        return new Report(1,"BOUNDED_CATALOG_PAGE",checked,rows.size(),afterId,limit,more,more?rows.get(rows.size()-1).id():null,
                "UNKNOWN_NO_SOURCE_TIMESTAMP",Map.copyOf(types),freeze(local),freeze(remote),Map.copyOf(mappingCounts),Map.copyOf(cacheCounts),new CacheWindow(oldest,newest),new ImportWindow(importKnown,rows.size()-importKnown,oldestImport,newestImport),List.copyOf(priorities));
    }
    private static void deadline(long start){if(System.nanoTime()-start>=Duration.ofSeconds(8).toNanos())throw new ResponseStatusException(HttpStatus.GATEWAY_TIMEOUT,"Coverage inspection deadline exceeded");}
    private static boolean media(String type){return "MOVIE".equals(type)||"TV".equals(type);}
    private static boolean gap(State state){return state==State.MISSING||state==State.INVALID||state==State.PARTIAL||state==State.NOT_STORED;}
    private static State text(String s,int max){if(s==null||s.codePoints().allMatch(c->Character.isWhitespace(c)||Character.isSpaceChar(c)))return State.MISSING;return s.codePointCount(0,s.length())>max?State.PARTIAL:State.AVAILABLE;}
    private static State duration(Integer n){return n==null?State.MISSING:n<1||n>1440?State.INVALID:State.AVAILABLE;}
    private static State date(LocalDate date){return date==null?State.MISSING:date.getYear()<1800||date.getYear()>2200?State.INVALID:State.AVAILABLE;}
    private static State local(Row row,Field field){
        boolean movie="MOVIE".equals(row.type()),tv="TV".equals(row.type());
        return switch(field){
            case TYPE->media(row.type())?State.AVAILABLE:State.INVALID;
            case TITLE->text(row.title(),200);case OVERVIEW->text(row.overview(),400);case GENRES->text(row.genres(),200);case RELEASE_DATE->date(row.date());
            case MOVIE_RUNTIME->movie?duration(row.runtime()):tv?State.NOT_APPLICABLE:State.UNKNOWN;
            case EPISODE_RUNTIME->tv?duration(row.episode()):movie?State.NOT_APPLICABLE:State.UNKNOWN;
            case CAST,DIRECTORS->media(row.type())?State.NOT_STORED:State.UNKNOWN;
            case CREATORS->tv?State.NOT_STORED:movie?State.NOT_APPLICABLE:State.UNKNOWN;
        };
    }
    private static State remote(String type,TmdbMetadata data,Field field){
        boolean movie="MOVIE".equals(type),tv="TV".equals(type);
        if(field==Field.MOVIE_RUNTIME&&tv||(field==Field.EPISODE_RUNTIME||field==Field.CREATORS)&&movie)return State.NOT_APPLICABLE;
        if(data==null)return State.UNKNOWN;
        return switch(field){
            case TYPE->State.AVAILABLE;case TITLE->text(data.title(),200);
            case OVERVIEW->data.overviewTruncated()?State.PARTIAL:text(data.overview(),2000);
            case GENRES->data.genres().isEmpty()?State.MISSING:State.AVAILABLE;case RELEASE_DATE->date(data.releaseDate());
            case MOVIE_RUNTIME->duration(data.runtimeMinutes());case EPISODE_RUNTIME->data.episodeRuntimeMinutes().isEmpty()?State.MISSING:duration(data.episodeRuntimeMinutes().stream().max(Integer::compareTo).orElseThrow());
            case CAST->!data.creditsAvailable()?State.UNKNOWN:data.cast().isEmpty()?State.MISSING:State.AVAILABLE;
            case DIRECTORS->!data.creditsAvailable()?State.UNKNOWN:data.directors().isEmpty()?State.MISSING:State.AVAILABLE;
            case CREATORS->data.creators().isEmpty()?State.MISSING:State.AVAILABLE;
        };
    }
    private static <E extends Enum<E>> EnumMap<E,Long> zeros(Class<E> type){var result=new EnumMap<E,Long>(type);for(var key:type.getEnumConstants())result.put(key,0L);return result;}
    private static Map<Field,Map<State,Long>> counts(){var result=new EnumMap<Field,Map<State,Long>>(Field.class);for(var f:Field.values())result.put(f,zeros(State.class));return result;}
    private static Map<Field,Map<State,Long>> freeze(Map<Field,Map<State,Long>> counts){var result=new EnumMap<Field,Map<State,Long>>(Field.class);counts.forEach((f,c)->result.put(f,Map.copyOf(c)));return Map.copyOf(result);}
}
