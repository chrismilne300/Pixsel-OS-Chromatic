package com.pixsel.link.lab18n;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.util.*;
import java.util.zip.CRC32;
import static com.pixsel.link.lab18n.ReadOnlyMediaGateway.*;
import static com.pixsel.link.lab18n.FixtureWifiWire.*;

public final class TestFixtureWifiWire {
    private static final String TOKEN="0123456789abcdef0123456789abcdef";
    private static final String NAME="Milo + & # %.GBC";
    private static final String PATH="GB/"+NAME;
    private static final int SIZE=32769;
    private static final byte[] ROM=new byte[SIZE];
    private static int tests;
    private static byte[] bytes(String s){return s.getBytes(StandardCharsets.UTF_8);}
    private static String text(byte[] b){return new String(b,StandardCharsets.UTF_8);}
    interface Test {void run()throws Exception;}
    private static void check(boolean b,String title){
        if(!b)throw new AssertionError(title);
        tests++;System.out.println("PASS "+title);
    }
    private static void reject(Test t,String title)throws Exception{
        try{t.run();throw new AssertionError("accepted "+title);}
        catch(IOException e){check(true,title);}
    }
    static class Stream extends ByteArrayInputStream {
        boolean closed;
        int reads;
        Stream(byte[] b){super(b);}
        public synchronized int read(byte[] b,int off,int len){reads++;return super.read(b,off,Math.min(len,113));}
        public void close(){closed=true;}
    }
    static class Mock implements FixtureExchange {
        final boolean internal;
        int epoch=1,requests,fileRequests,checksums,listRequests;
        boolean present=true,swap=false,wrongCrc=false;
        String id="r43-fixture-01",qualification="fixture";
        String session="{\"token\":\""+TOKEN+"\",\"api_version\":1}";
        String rows="{\"name\":\"Milo + & # %.GBC\",\"directory\":false,\"size\":"+SIZE+"}\n";
        String root="{\"name\":\"GB\",\"directory\":true,\"size\":0}\n"+
                "{\"name\":\"Milo \\u00e9 \\ud83d\\ude3a.gb\",\"directory\":false,\"size\":32}\r\n";
        String faultRoute="",fault="";
        byte[] customBody;
        Stream last;
        List<String> audit=new ArrayList<>();
        Mock(){this(false);}
        Mock(boolean i){internal=i;}
        String media(){return "{\"backend\":\"kaico_sd\",\"media_id\":\""+id+"\",\"epoch\":"+epoch+
                ",\"present\":"+present+",\"read_only\":true,\"qualification\":\""+qualification+"\"}";}
        public Reply exchange(Request req)throws IOException{
            requests++;audit.add(req.method+" "+req.target);
            byte[] data;int status=200;
            Map<String,List<String>> h=new LinkedHashMap<>();
            String route=req.target.split("\\?",2)[0];
            if(route.equals("/api/session")) {
                if(!req.method.equals("POST")||!text(req.body()).equals("{\"code\":\"123456\"}")||
                       !"application/json".equals(req.headers.get("Content-Type"))||req.headers.containsKey("X-ChroMagic-Token"))
                    throw new AssertionError("invalid pairing request");
                data=bytes(session);
            }else{
                if(!req.method.equals("GET") || req.body()!=null || !TOKEN.equals(req.headers.get("X-ChroMagic-Token")))
                    throw new AssertionError("unexpected request");
                if(route.equals("/api/media")){
                    if(internal || !req.target.equals("/api/media") || req.headers.containsKey("X-Pixsel-Media-Id"))
                        throw new AssertionError("invalid discovery");
                    data=bytes(media());
                }else{
                    if(!internal){
                        if(!id.equals(req.headers.get("X-Pixsel-Media-Id"))||
                               !Integer.toString(epoch).equals(req.headers.get("X-Pixsel-Media-Epoch")))
                            throw new IOException("stale fixture media");
                        h.put("x-pixsel-media-id",Collections.singletonList(id));
                        h.put("x-pixsel-media-epoch",Collections.singletonList(Integer.toString(epoch)));
                    }
                    if(route.equals("/api/list")) {
                        listRequests++;
                        if(req.target.equals("/api/list?path=%2F"))data=bytes(root);
                        else if(req.target.equals("/api/list?path=%2FGB"))data=bytes(rows);
                        else throw new AssertionError("bad list path: "+req.target);
                    }else if(route.equals("/api/file")||route.equals("/api/checksum")){
                        if(!req.target.equals(route+"?path=%2FGB%2FMilo%20%2B%20%26%20%23%20%25.GBC"))
                            throw new AssertionError("bad file path: "+req.target);
                        if(route.equals("/api/file")){
                            fileRequests++;data=ROM.clone();
                            if(swap)epoch++;
                        }else{
                            checksums++;CRC32 crc=new CRC32();crc.update(ROM);
                            data=bytes(String.format(Locale.ROOT,"{\"crc32\":\"%08x\",\"bytes\":%d}",crc.getValue()^(wrongCrc?1:0),SIZE));
                        }
                    }else throw new AssertionError("unexpected route "+route);
                }
            }
            if(route.equals(faultRoute) && fault.equals("custom"))data=customBody;
            h.put("Content-Length",Collections.singletonList(Integer.toString(data.length)));
            if(route.equals(faultRoute))switch(fault){
                case "duplicate":h.put("X-Pixsel-Media-Id",Collections.singletonList(id));break;
                case "missing":h.remove("x-pixsel-media-id");break;
                case "epoch":h.put("x-pixsel-media-epoch",Collections.singletonList("999"));break;
                case "gzip":h.put("Content-Encoding",Collections.singletonList("gzip"));break;
                case "lengthduplicate":h.put("content-length",Collections.singletonList(Integer.toString(data.length)));break;
                case "truncated":h.put("Content-Length",Collections.singletonList(Integer.toString(data.length+1)));break;
                case "extra":h.put("Content-Length",Collections.singletonList(Integer.toString(data.length-1)));break;
                case "oversize":h.put("Content-Length",Collections.singletonList(Integer.toString(MAX_LIST+1)));break;
                case "noheader":h.remove("Content-Length");break;
                case "404":status=404;break;
                case "302":status=302;break;
                case "unannouncedOversize":
                    h.remove("Content-Length");data=new byte[MAX_LIST+1];break;
            }
            last=new Stream(data);
            return new Reply(status,h,last);
        }
    }
    static FixtureWifiWire wire(Mock m)throws IOException{return new FixtureWifiWire(m.internal?Backend.CHROMATIC_INTERNAL_SD:Backend.KAICO_SD,m,"123456");}
    static ReadOnlyMediaGateway gate(Mock m,FixtureWifiWire w)throws IOException{return new ReadOnlyMediaGateway(m.internal?Backend.CHROMATIC_INTERNAL_SD:Backend.KAICO_SD,w);}
    static void listReject(String row,String label)throws Exception{
        Mock m=new Mock();FixtureWifiWire w=wire(m);ReadOnlyMediaGateway g=gate(m,w);m.root=row;
        reject(()->g.listDirectory(""),label);
    }
    static void fault(String key,String label)throws Exception{
        Mock m=new Mock();FixtureWifiWire w=wire(m);ReadOnlyMediaGateway g=gate(m,w);
        m.faultRoute="/api/list";m.fault=key;
        reject(()->g.listDirectory(""),label);
        if(!m.last.closed)throw new AssertionError("failed stream was not closed");
        int previous=m.requests;
        reject(()->g.listDirectory(""),label+" latches session");
        if(m.requests!=previous)throw new AssertionError("closed session sent request");
    }
    static void pairingReject(String session,String label)throws Exception{
        Mock m=new Mock();m.session=session;
        reject(()->wire(m),label);
    }
    public static void main(String[] args)throws Exception {
        for(int i=0;i<ROM.length;i++)ROM[i]=(byte)(i^i>>>7);
        Mock m=new Mock();FixtureWifiWire w=wire(m);ReadOnlyMediaGateway g=gate(m,w);
        List<Entry> rows=g.listDirectory("");
        check(rows.size()==2&&rows.get(0).directory&&rows.get(1).name.equals("Milo é 😺.gb"),"root and Unicode NDJSON");
        check(g.listDirectory("GB").get(0).name.equals(NAME),"nested directory over quoted path");
        check(Arrays.equals(g.readRom(PATH),ROM)&&m.fileRequests==1&&m.checksums==1,"fragmented 32769-byte response, CRC and size");
        check(m.audit.contains("GET /api/file?path=%2FGB%2FMilo%20%2B%20%26%20%23%20%25.GBC"),"pinned Magic Trick query encoding");
        m.root="";check(g.listDirectory("").isEmpty(),"authentic empty");
        m.root="{\"name\":\"NEW.GB\",\"directory\":false,\"size\":9}";
        check(g.listDirectory("").get(0).name.equals("NEW.GB"),"fresh no-cache listing");
        check(m.last.closed,"successful response streams closed");
        w.close();int n=m.requests;
        reject(()->g.listDirectory(""),"explicit close");
        check(n==m.requests,"closed wire sends no requests");

        Mock old=new Mock(true);FixtureWifiWire ow=wire(old);ReadOnlyMediaGateway og=gate(old,ow);
        check(og.backend()==Backend.CHROMATIC_INTERNAL_SD&&Arrays.equals(og.readRom(PATH),ROM)&&old.audit.stream().noneMatch(s->s.contains("/api/media")),"explicit internal profile, no Kaico discovery");
        Mock internal=new Mock(true);FixtureWifiWire iw=wire(internal);
        reject(()->new ReadOnlyMediaGateway(Backend.KAICO_SD,iw),"internal cannot masquerade as Kaico");

        Mock phys=new Mock();phys.qualification="physical";FixtureWifiWire pw=wire(phys);
        reject(()->gate(phys,pw),"physical capability rejected");
        Mock absent=new Mock();absent.present=false;FixtureWifiWire aw=wire(absent);
        reject(()->gate(absent,aw),"absent media");
        Mock swap=new Mock();FixtureWifiWire sw=wire(swap);ReadOnlyMediaGateway sg=gate(swap,sw);
        swap.swap=true;reject(()->sg.readRom(PATH),"media swap after binary read");
        Mock crc=new Mock();FixtureWifiWire cw=wire(crc);ReadOnlyMediaGateway cg=gate(crc,cw);
        crc.wrongCrc=true;reject(()->cg.readRom(PATH),"CRC mismatch blocked by R42 gateway");
        Mock oversized=new Mock();FixtureWifiWire ovw=wire(oversized);ReadOnlyMediaGateway ovg=gate(oversized,ovw);
        oversized.rows=oversized.rows.replace(Integer.toString(SIZE),Integer.toString(MAX_ROM+1));
        reject(()->ovg.readRom(PATH),"oversized directory row before file request");
        check(oversized.fileRequests==0,"zero file requests above declared size limit");

        Mock save=new Mock();FixtureWifiWire savew=wire(save);Media sm=savew.media();int before=save.requests;
        reject(()->savew.file("GB/user.sav",sm),"direct wire call blocks save");
        check(save.requests==before,"save request never dispatched");
        Mock tr=new Mock();FixtureWifiWire tw=wire(tr);Media tm=tw.media();before=tr.requests;
        reject(()->tw.list("../GB",tm),"direct traversal blocked");
        check(tr.requests==before,"traversal never dispatched");
        Mock badPath=new Mock();FixtureWifiWire bp=wire(badPath);Media bm=bp.media();
        reject(()->bp.file("GB/\ud800.gb",bm),"unpaired surrogate path blocked");
        Mock unauthorized=new Mock();FixtureWifiWire una=wire(unauthorized);Media actual=una.media();
        reject(()->una.list("",new Media(Backend.KAICO_SD,actual.id,2,true,true,true)),"fabricated expected epoch denied");
        Mock badCode=new Mock();reject(()->new FixtureWifiWire(Backend.KAICO_SD,badCode,"abc123"),"non-numeric pairing blocked");
        check(badCode.requests==0,"invalid pairing never dispatched");
        pairingReject("{\"token\":\""+TOKEN+"\",\"token\":\""+TOKEN+"\",\"api_version\":1}","duplicate session token");
        pairingReject("{\"token\":\""+TOKEN+"\",\"api_version\":2}","unsupported session version");
        pairingReject("{\"token\":\""+TOKEN+"\",\"api_version\":1,\"extra\":true}","strict session fields");
        listReject("{\"name\":\"a.gb\",\"name\":\"b.gb\",\"directory\":false,\"size\":4}","duplicate row key");
        listReject("{\"name\":\"a.gb\",\"directory\":\"false\",\"size\":4}","boolean type confusion");
        listReject("{\"name\":\"a.gb\",\"directory\":false,\"size\":4e0}","floating integer refused");
        listReject("{\"name\":\"a.gb\",\"directory\":false,\"size\":04}","leading zero refused");
        listReject("{\"name\":\"a.gb\",\"directory\":false,\"size\":-1}","negative size refused");
        listReject("{\"name\":\"a.gb\",\"directory\":false,\"size\":9223372036854775808}","size overflow refused");
        listReject("{\"name\":\"a.gb\",\"directory\":false,\"size\":4294967296}","size above FAT32 limit");
        listReject("{\"name\":\"GB\",\"directory\":true,\"size\":1}","nonzero directory size");
        listReject("{\"name\":\"a.gb\",\"directory\":false,\"size\":4} trailing","JSON trailing data");
        listReject("{\"name\":\"a.gb\",\"directory\":false,\"size\":4,}","trailing comma");
        listReject("{\"name\":\"a.gb\",\"directory\":false,\"size\":4}\n{\"name\":\"A.GB\",\"directory\":false,\"size\":4}","case-collision");
        listReject("{\"name\":\"\\ud800.gb\",\"directory\":false,\"size\":4}","invalid JSON surrogate");
        listReject("{\"name\":\"\\u0000.gb\",\"directory\":false,\"size\":4}","encoded control in file name");
        listReject("{\"name\":\"../a.gb\",\"directory\":false,\"size\":4}","traversal in row name");
        Mock malformed=new Mock();FixtureWifiWire mw=wire(malformed);ReadOnlyMediaGateway mg=gate(malformed,mw);
        malformed.faultRoute="/api/list";malformed.fault="custom";malformed.customBody=new byte[]{(byte)0xc0,(byte)0x80};
        reject(()->mg.listDirectory(""),"noncanonical UTF-8 refused");
        fault("duplicate","duplicate media headers");fault("missing","missing media header");
        fault("epoch","mismatched media epoch");fault("gzip","unexpected content encoding");
        fault("lengthduplicate","duplicate length");fault("truncated","truncated body");
        fault("extra","extra bytes beyond length");fault("oversize","announced body exceeds limit");
        fault("unannouncedOversize","stream exceeds limit with no header");
        fault("404","404 not empty directory");fault("302","redirect refused");

        Mock nohdr=new Mock();FixtureWifiWire nw=wire(nohdr);ReadOnlyMediaGateway ng=gate(nohdr,nw);
        nohdr.faultRoute="/api/list";nohdr.fault="noheader";
        check(ng.listDirectory("").size()==2,"bounded chunked/no-length reply accepted");
        System.out.println("PASS "+tests+" checks; injected fixture streams only, no sockets/device/writes");
    }
}
