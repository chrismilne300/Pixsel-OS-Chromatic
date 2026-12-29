package com.pixsel.link.lab18n;
import java.io.*;
import java.net.URLDecoder;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;
import java.util.zip.CRC32;
import static com.pixsel.link.lab18n.ReadOnlyMediaGateway.*;
import static com.pixsel.link.lab18n.FixtureWifiWire.*;

public final class TestFixtureRomTransfer {
    static byte[] ROM;
    static final String TOKEN="aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa";
    static final String ID="r44-fixture";
    static byte[] bytes(String s){return s.getBytes(StandardCharsets.UTF_8);}
    static class Mock implements FixtureExchange,FixtureRomTransfer.FixtureCommit {
        final Map<String,byte[]> files=new LinkedHashMap<>();
        int epoch=1, commits=0, requests=0;
        boolean present=true;
        String fault="", qualification="fixture";
        Mock(){files.put("Keep.gb",ROM.clone());}
        public Reply exchange(Request q)throws IOException {
            requests++;String route=q.target.split("\\?",2)[0];
            Map<String,List<String>> h=new LinkedHashMap<>();byte[] data;
            if(route.equals("/api/session")){
                if(!q.method.equals("POST"))throw new IOException("pair route");
                data=bytes("{\"token\":\""+TOKEN+"\",\"api_version\":1}");
            }else{
                if(!q.method.equals("GET")||!TOKEN.equals(q.headers.get("X-ChroMagic-Token")))throw new IOException("route refused");
                if(route.equals("/api/media"))data=bytes("{\"backend\":\"kaico_sd\",\"media_id\":\""+ID+"\",\"epoch\":"+epoch+
                    ",\"present\":"+present+",\"read_only\":true,\"qualification\":\""+qualification+"\"}");
                else {
                    if(!ID.equals(q.headers.get("X-Pixsel-Media-Id"))||!Integer.toString(epoch).equals(q.headers.get("X-Pixsel-Media-Epoch")))throw new IOException("stale");
                    h.put("X-Pixsel-Media-Id",List.of(ID));h.put("X-Pixsel-Media-Epoch",List.of(Integer.toString(epoch)));
                    String p=URLDecoder.decode(q.target.split("path=",2)[1],StandardCharsets.UTF_8);
                    if(route.equals("/api/list")&&p.equals("/GB")){
                        StringBuilder s=new StringBuilder();
                        files.forEach((n,b)->s.append("{\"name\":\"").append(n).append("\",\"directory\":false,\"size\":").append(b.length).append("}\n"));
                        data=bytes(s.toString());
                    }else{
                        byte[] b=files.get(p.substring(4));if(b==null)throw new IOException("missing");
                        if(route.equals("/api/file")){data=b.clone();if(fault.equals("corrupt"))data[0]^=1;}
                        else if(route.equals("/api/checksum")){
                            CRC32 crc=new CRC32();crc.update(b);
                            data=bytes(String.format(Locale.ROOT,"{\"crc32\":\"%08x\",\"bytes\":%d}",crc.getValue(),b.length));
                        }else throw new IOException("unknown route");
                    }
                }
            }
            h.put("Content-Length",List.of(Integer.toString(data.length)));
            return new Reply(200,h,new ByteArrayInputStream(data));
        }
        public Bound<Boolean> commit(String path,byte[] data,Media expected)throws IOException{
            if(!expected.fixture||epoch!=expected.epoch||!ID.equals(expected.id))throw new IOException("unqualified");
            commits++;if(fault.equals("abort"))throw new IOException("fail before commit");
            String name=path.substring(3);if(files.containsKey(name))throw new IOException("exists");
            files.put(name,data.clone());
            if(fault.equals("after"))epoch++;
            return new Bound<>(ID,expected.epoch,!fault.equals("ack"));
        }
    }
    static FixtureRomTransfer transfer(Mock mock)throws IOException{
        return new FixtureRomTransfer(new FixtureWifiWire(Backend.KAICO_SD,mock,"012345"),mock);
    }
    interface Test{void run()throws Exception;}
    static void deny(Test t)throws Exception{try{t.run();throw new AssertionError("accepted forbidden");}catch(IOException e){}}
    static void check(boolean b)throws IOException{if(!b)throw new IOException("assertion failed");}
    public static void main(String[] args)throws Exception{
        ROM=Files.readAllBytes(Path.of(args[0]));check(ROM.length==32768);
        Mock m=new Mock();FixtureRomTransfer f=transfer(m);
        FixtureRomTransfer.Receipt r=f.send("GB/Pixsel R37 actual.gb",ROM);
        check(r.bytes==ROM.length&&r.sha256.equals("a9f121c8b4d59adff8fd3659468a0fc0da2cf1e7d51669d3b3aeceeeed22acf7")&&m.commits==1);
        check(Arrays.equals(m.files.get("Pixsel R37 actual.gb"),ROM));
        System.out.println("PASS original ROM transfer/readback");
        deny(()->f.send("GB/other.gb",ROM));check(m.commits==1);System.out.println("PASS no retry");
        for(String path:List.of("GB/KEEP.GB","GB/../bad.gb","GB/other.sav")){
            Mock x=new Mock();FixtureRomTransfer a=transfer(x);
            deny(()->a.send(path,ROM));check(x.commits==0);System.out.println("PASS rejected "+path);
        }
        for(String fault:List.of("abort","after","ack","corrupt")){
            Mock x=new Mock();FixtureRomTransfer a=transfer(x);x.fault=fault;
            deny(()->a.send("GB/Test.gb",ROM));check(x.commits==1);check(x.files.containsKey("Test.gb")!=fault.equals("abort"));
            deny(()->a.send("GB/Test.gb",ROM));check(x.commits==1);System.out.println("PASS "+fault);
        }
        Mock stale=new Mock();FixtureRomTransfer a=transfer(stale);stale.epoch++;
        deny(()->a.send("GB/Test.gb",ROM));check(stale.commits==0);System.out.println("PASS stale media");
        Mock physical=new Mock();physical.qualification="physical";
        deny(()->transfer(physical));check(physical.commits==0);System.out.println("PASS physical qualification refused");
        System.out.println("TOTAL 11");
    }
}
