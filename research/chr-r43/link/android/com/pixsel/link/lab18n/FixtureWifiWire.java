package com.pixsel.link.lab18n;

import java.io.ByteArrayOutputStream;
import java.io.Closeable;
import java.io.IOException;
import java.io.InputStream;
import java.nio.ByteBuffer;
import java.nio.CharBuffer;
import java.nio.charset.CharacterCodingException;
import java.nio.charset.CodingErrorAction;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.Collections;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import static com.pixsel.link.lab18n.ReadOnlyMediaGateway.*;

/**
 * CHR-R43. Restricted host fixture adapter for the unchanged R42 gateway.
 * Magic Trick v1 beta.40 read framing (not a network client); proposed
 * Kaico media binding is a Pixsel extension and cannot attest hardware.
 *
 * No device address, socket, mutable route, retries or live transport.
 */
public final class FixtureWifiWire implements Wire, Closeable {
    public static final int MAX_JSON = 65536, MAX_LIST = 1024 * 1024;
    private static final String TOKEN = "X-ChroMagic-Token";
    private static final String MEDIA_ID = "X-Pixsel-Media-Id";
    private static final String MEDIA_EPOCH = "X-Pixsel-Media-Epoch";

    public static final class Request {
        public final String method, target;
        public final Map<String,String> headers;
        private final byte[] body;
        private Request(String method, String target, Map<String,String> headers, byte[] body) {
            this.method=method; this.target=target;
            this.headers=Collections.unmodifiableMap(new LinkedHashMap<>(headers));
            this.body=body==null? null:body.clone();
        }
        public byte[] body() { return body==null?null:body.clone(); }
    }
    public static final class Reply implements Closeable {
        public final int status;
        private final Map<String,List<String>> headers;
        private final InputStream body;
        public Reply(int status, Map<String,List<String>> headers, InputStream body) {
            this.status=status; this.body=body;
            // Response header duplicates must survive the fixture boundary.
            this.headers=new LinkedHashMap<>();
            if(headers!=null) for(Map.Entry<String,List<String>> e:headers.entrySet())
                this.headers.put(e.getKey(),e.getValue()==null?null:new ArrayList<>(e.getValue()));
        }
        public void close() throws IOException { if(body!=null) body.close(); }
        String header(String name) throws IOException {
            String value=null; int count=0;
            for (Map.Entry<String,List<String>> e:headers.entrySet()) {
                if (e.getKey()==null || e.getValue()==null) throw invalid("malformed header");
                if (e.getKey().equalsIgnoreCase(name)) {
                    for (String s:e.getValue()) {
                        if(s==null || s.indexOf('\r')>=0 || s.indexOf('\n')>=0)
                            throw invalid("invalid header");
                        value=s; count++;
                    }
                    if(e.getValue().isEmpty()) throw invalid("empty header list");
                }
            }
            if(count>1) throw invalid("duplicate header");
            return value;
        }
    }
    @FunctionalInterface public interface FixtureExchange {
        // No default implementation. Only a controlled host fixture may supply it.
        Reply exchange(Request request) throws IOException;
    }

    private final Backend backend;
    private final FixtureExchange exchange;
    private String token;
    private boolean closed;
    private Media pinned;

    public FixtureWifiWire(Backend backend, FixtureExchange exchange, String code) throws IOException {
        if(backend==null || exchange==null || code==null || !code.matches("[0-9]{6}"))
            throw invalid("fixture backend and six-digit code required");
        this.backend=backend; this.exchange=exchange;
        Map<String,String> h=new LinkedHashMap<>();
        h.put("Content-Type","application/json");
        try {
            Request req=new Request("POST","/api/session",h,("{\"code\":\""+code+"\"}").getBytes(StandardCharsets.UTF_8));
            Map<String,Object> m=FlatJson.decode(perform(req,MAX_JSON,null));
            keys(m,"token","api_version");
            String t=str(m,"token");
            if(!t.matches("[0-9a-f]{32}") || number(m,"api_version")!=1)
                throw invalid("session schema/version refused");
            token=t;
        } catch (IOException e) { close(); throw e; }
    }
    public synchronized void close() { token=null; pinned=null; closed=true; }
    private static IOException invalid(String s) { return new IOException(s); }
    private void ensureOpen() throws IOException {
        if(closed || token==null) throw invalid("fixture session closed");
    }

    private byte[] perform(Request req,int limit,Media expected) throws IOException {
        try(Reply reply=exchange.exchange(req)) {
            if(reply==null || reply.status!=200 || reply.body==null)
                throw invalid("missing/non-200 fixture response");
            String id=reply.header(MEDIA_ID), epoch=reply.header(MEDIA_EPOCH);
            if(expected!=null) {
                if(!expected.id.equals(id) || !Integer.toString(expected.epoch).equals(epoch))
                    throw invalid("stale or missing media headers");
            } else if(id!=null || epoch!=null) {
                throw invalid("unexpected unbound media headers");
            }
            String contentEncoding=reply.header("Content-Encoding");
            if(contentEncoding!=null && !contentEncoding.equalsIgnoreCase("identity"))
                throw invalid("unsupported content encoding");
            String length=reply.header("Content-Length");
            int declared=-1;
            if(length!=null) {
                if(!length.matches("0|[1-9][0-9]{0,9}")) throw invalid("invalid Content-Length");
                long n;
                try{n=Long.parseLong(length);}catch(NumberFormatException e){throw invalid("invalid Content-Length");}
                if(n>limit) throw invalid("response exceeds bound");
                declared=(int)n;
            }
            ByteArrayOutputStream out=new ByteArrayOutputStream();
            byte[] buffer=new byte[4096]; int count=0;
            while(true) {
                int n=reply.body.read(buffer,0,Math.min(buffer.length,limit+1-count));
                if(n==-1) break;
                if(n<=0 || n>buffer.length || n>limit+1-count)
                    throw invalid("invalid or stalled response stream");
                count+=n;
                if(count>limit || (declared>=0 && count>declared))
                    throw invalid("response exceeds bound");
                out.write(buffer,0,n);
            }
            if(declared>=0 && declared!=count) throw invalid("truncated response");
            return out.toByteArray();
        } catch(IOException e) { close(); throw e; }
    }

    private synchronized byte[] get(String route,String path,int limit,Media expected) throws IOException {
        ensureOpen();
        // Internal methods produce exactly these four route names; no arbitrary HTTP API.
        Map<String,String> h=new LinkedHashMap<>();
        h.put(TOKEN,token);
        if(expected!=null) {
            h.put(MEDIA_ID,expected.id); h.put(MEDIA_EPOCH,Integer.toString(expected.epoch));
        }
        return perform(new Request("GET","/api/"+route+(path==null?"":"?path="+quote("/"+path)),h,null),limit,expected);
    }

    private void sameExpected(Media expected) throws IOException {
        ensureOpen();
        if(backend==Backend.KAICO_SD) {
            if(pinned==null || expected==null || expected.backend!=Backend.KAICO_SD ||
                    !expected.present || !expected.readOnly || !expected.fixture ||
                    !pinned.id.equals(expected.id) || pinned.epoch!=expected.epoch)
                throw invalid("no matching pinned fixture");
        } else if(expected!=null) throw invalid("internal storage is not Kaico");
    }
    @Override public synchronized Media media() throws IOException {
        ensureOpen();
        try {
            if(backend!=Backend.KAICO_SD) throw invalid("media discovery is Kaico extension only");
            Map<String,Object> m=FlatJson.decode(get("media",null,MAX_JSON,null));
            keys(m,"backend","media_id","epoch","present","read_only","qualification");
            String id=str(m,"media_id"); long epoch=number(m,"epoch");
            if(!str(m,"backend").equals("kaico_sd") || !str(m,"qualification").equals("fixture") ||
                    !bool(m,"present") || !bool(m,"read_only") ||
                    !id.matches("[A-Za-z0-9_-]{1,64}") || epoch<1 || epoch>Integer.MAX_VALUE)
                throw invalid("Kaico fixture not qualified");
            Media found=new Media(backend,id,(int)epoch,true,true,true);
            if(pinned!=null && (!pinned.id.equals(id) || pinned.epoch!=epoch))
                throw invalid("fixture changed");
            pinned=found;
            return found;
        } catch(IOException e){close();throw e;}
    }
    private static <T> Bound<T> bound(Media m,T data) {
        return new Bound<>(m==null?null:m.id,m==null?0:m.epoch,data);
    }

    @Override public synchronized Bound<List<Entry>> list(String path,Media expected) throws IOException {
        try {
            sameExpected(expected); validPath(path,true);
            String body=utf8(get("list",path,MAX_LIST,expected));
            List<Entry> rows=new ArrayList<>(); Set<String> names=new HashSet<>();
            int start=0;
            while(start<body.length()) {
                int end=body.indexOf('\n',start);
                if(end<0) end=body.length();
                String line=body.substring(start,end); start=end+1;
                // Permit completely empty response or blank whitespace lines only.
                if(line.trim().isEmpty()) {
                    for(int i=0;i<line.length();i++)
                        if(line.charAt(i)!=' '&&line.charAt(i)!='\t'&&line.charAt(i)!='\r')
                            throw invalid("invalid blank list line");
                    continue;
                }
                if(rows.size()>=MAX_ROWS) throw invalid("too many rows");
                Map<String,Object> m=FlatJson.decode(line); keys(m,"name","directory","size");
                String name=str(m,"name"); validPath(name,false);
                boolean dir=bool(m,"directory"); long size=number(m,"size");
                if(name.contains("/") || size>0xffffffffL || (dir&&size!=0) ||
                       !names.add(name.toLowerCase(Locale.ROOT))) throw invalid("invalid directory metadata");
                rows.add(new Entry(name,dir,size));
            }
            return bound(expected,Collections.unmodifiableList(rows));
        } catch(IOException e){close();throw e;}
    }
    @Override public synchronized Bound<byte[]> file(String path,Media expected)throws IOException {
        try {
            sameExpected(expected); romPath(path);
            byte[] b=get("file",path,MAX_ROM,expected);
            if(b.length==0) throw invalid("empty ROM");
            return bound(expected,b);
        }catch(IOException e){close();throw e;}
    }
    @Override public synchronized Bound<Checksum> checksum(String path,Media expected)throws IOException {
        try {
            sameExpected(expected); romPath(path);
            Map<String,Object> m=FlatJson.decode(get("checksum",path,MAX_JSON,expected));
            keys(m,"crc32","bytes");
            String crc=str(m,"crc32"); long size=number(m,"bytes");
            if(!crc.matches("[0-9a-fA-F]{8}")||size<1||size>MAX_ROM) throw invalid("invalid checksum");
            return bound(expected,new Checksum(Long.parseLong(crc,16),size));
        }catch(IOException e){close();throw e;}
    }

    private static void romPath(String path)throws IOException {
        validPath(path,false);
        String s=path.toLowerCase(Locale.ROOT);
        if(!s.endsWith(".gb") && !s.endsWith(".gbc")) throw invalid("not a GB/GBC ROM");
    }
    private static void validPath(String path,boolean root)throws IOException {
        if(path==null || utf8Bytes(path).length>255) throw invalid("invalid path");
        if(root && path.isEmpty())return;
        for(int i=0;i<path.length();i++) {
            char c=path.charAt(i);
            if(c<32||c==127||"\\:*?\"<>|".indexOf(c)>=0) throw invalid("unsafe path");
        }
        for(String p:path.split("/",-1))
            if(p.isEmpty() || p.startsWith(".") || p.endsWith(".") || p.endsWith(" "))
                throw invalid("unsafe path component");
    }
    private static byte[] utf8Bytes(String s)throws IOException {
        try{
            ByteBuffer b=StandardCharsets.UTF_8.newEncoder().onMalformedInput(CodingErrorAction.REPORT)
                    .onUnmappableCharacter(CodingErrorAction.REPORT).encode(CharBuffer.wrap(s));
            byte[] r=new byte[b.remaining()]; b.get(r); return r;
        }catch(CharacterCodingException e){throw invalid("invalid UTF-16 string");}
    }
    private static String utf8(byte[] b)throws IOException {
        try {return StandardCharsets.UTF_8.newDecoder().onMalformedInput(CodingErrorAction.REPORT)
                .onUnmappableCharacter(CodingErrorAction.REPORT).decode(ByteBuffer.wrap(b)).toString();}
        catch(CharacterCodingException e){throw invalid("invalid UTF-8");}
    }
    private static String quote(String s)throws IOException {
        final String hex="0123456789ABCDEF"; StringBuilder out=new StringBuilder();
        for(byte b:utf8Bytes(s)) {int n=b&255;
            if(n>=65&&n<=90 || n>=97&&n<=122 || n>=48&&n<=57 || n=='-'||n=='_'||n=='.'||n=='~')out.append((char)n);
            else out.append('%').append(hex.charAt(n>>>4)).append(hex.charAt(n&15));
        }
        return out.toString();
    }
    private static void keys(Map<String,Object> o,String... fields)throws IOException {
        if(o.size()!=fields.length) throw invalid("unexpected schema keys");
        for(String s:fields) if(!o.containsKey(s))throw invalid("missing schema key");
    }
    private static String str(Map<String,Object> m,String k)throws IOException {
        Object v=m.get(k);if(!(v instanceof String))throw invalid("expected string");return (String)v;
    }
    private static long number(Map<String,Object> m,String k)throws IOException {
        Object v=m.get(k);if(!(v instanceof Long))throw invalid("expected unsigned integer");return (Long)v;
    }
    private static boolean bool(Map<String,Object> m,String k)throws IOException {
        Object v=m.get(k);if(!(v instanceof Boolean))throw invalid("expected boolean");return (Boolean)v;
    }

    /** Narrow JSON grammar: exactly one flat object with strings, booleans and unsigned integer values.
     * Unsupported JSON constructs (arrays, null, nested objects, floats) are rejected, not interpreted.
     */
    private static final class FlatJson {
        final String s; int i;
        FlatJson(String text){s=text;}
        static Map<String,Object> decode(byte[] b)throws IOException {return decode(utf8(b));}
        static Map<String,Object> decode(String s)throws IOException {
            if(s.length()>MAX_JSON) throw invalid("oversize JSON object");
            FlatJson p=new FlatJson(s); return p.object();
        }
        void ws(){while(i<s.length() && " \t\r\n".indexOf(s.charAt(i))>=0)i++;}
        boolean take(char c){ws();if(i<s.length()&&s.charAt(i)==c){i++;return true;}return false;}
        void expect(char c)throws IOException{if(!take(c))throw invalid("invalid JSON");}
        Map<String,Object> object()throws IOException{
            Map<String,Object> values=new LinkedHashMap<>();expect('{');
            if(!take('}')){
                do {
                    if(values.size()>=16)throw invalid("too many JSON fields");
                    String k=string();expect(':');Object v=value();
                    if(values.put(k,v)!=null)throw invalid("duplicate JSON key");
                }while(take(','));
                expect('}');
            }
            ws();if(i!=s.length())throw invalid("JSON trailing data");return values;
        }
        Object value()throws IOException{
            ws();if(i>=s.length())throw invalid("missing JSON value");
            char c=s.charAt(i);
            if(c=='"')return string();
            if(s.startsWith("true",i)){i+=4;return true;}
            if(s.startsWith("false",i)){i+=5;return false;}
            if(c<'0'||c>'9')throw invalid("unsupported JSON value");
            int start=i++;
            while(i<s.length()&&s.charAt(i)>='0'&&s.charAt(i)<='9')i++;
            String n=s.substring(start,i);
            if(n.length()>19 || (n.length()>1&&n.charAt(0)=='0'))throw invalid("invalid JSON integer");
            try{return Long.parseLong(n);}catch(NumberFormatException e){throw invalid("integer overflow");}
        }
        String string()throws IOException{
            expect('"');StringBuilder out=new StringBuilder();
            while(i<s.length()){
                char c=s.charAt(i++);
                if(c=='"'){String r=out.toString();utf8Bytes(r);return r;}
                if(c<32)throw invalid("raw JSON control");
                if(c=='\\'){
                    if(i>=s.length())throw invalid("truncated JSON escape");
                    c=s.charAt(i++);
                    switch(c){
                        case '"':case '\\':case '/':break;
                        case 'b':c='\b';break;case 'f':c='\f';break;case 'n':c='\n';break;
                        case 'r':c='\r';break;case 't':c='\t';break;
                        case 'u':
                            int value=0;
                            for(int j=0;j<4;j++){
                                if(i>=s.length())throw invalid("truncated unicode escape");
                                char h=s.charAt(i++);
                                int x=h>='0'&&h<='9'?h-'0':h>='A'&&h<='F'?h-'A'+10:h>='a'&&h<='f'?h-'a'+10:-1;
                                if(x<0)throw invalid("bad unicode escape");
                                value=value*16+x;
                            }
                            c=(char)value;break;
                        default:throw invalid("invalid JSON escape");
                    }
                }
                out.append(c);
            }
            throw invalid("unterminated JSON string");
        }
    }
}
