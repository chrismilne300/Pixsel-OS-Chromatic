package com.pixsel.link.lab18n;

import java.io.IOException;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import java.util.zip.CRC32;
import static com.pixsel.link.lab18n.ReadOnlyMediaGateway.*;

class TestReadOnlyMediaGateway {
    static final byte[] ROM = new byte[32768];
    static int tests;
    interface Action { void run() throws IOException; }
    static void check(boolean b, String label) {
        if (!b) throw new AssertionError(label);
        tests++;
        System.out.println("PASS "+label);
    }
    static void reject(Action a, String label) {
        try { a.run(); throw new AssertionError("accepted "+label); }
        catch (IOException good) { check(true,label); }
    }
    static class Mock implements Wire {
        Backend backend = Backend.KAICO_SD;
        String id="fixture-kaico";
        int epoch=1, listCalls, fileCalls;
        boolean present=true, readonly=true, fixture=true, binding=true, badCrc=false, swapAfterFile=false, absentList=false;
        List<Entry> rows=new ArrayList<>(Arrays.asList(new Entry("Demo & sample.GBC", false, ROM.length)));
        public Media media() { return new Media(backend,id,epoch,present,readonly,fixture); }
        <T> Bound<T> bound(T data) { return new Bound<>(binding?id:null,binding?epoch:0,data); }
        public Bound<List<Entry>> list(String path, Media expected) throws IOException {
            ++listCalls;
            if (absentList) throw new IOException("missing");
            return bound(new ArrayList<>(rows));
        }
        public Bound<byte[]> file(String path, Media expected) {
            ++fileCalls;
            Bound<byte[]> data=bound(ROM);
            if (swapAfterFile) epoch++;
            return data;
        }
        public Bound<Checksum> checksum(String path, Media expected) {
            CRC32 crc=new CRC32();
            crc.update(ROM);
            return bound(new Checksum(crc.getValue()^(badCrc?1:0),ROM.length));
        }
    }
    public static void main(String[] args) throws IOException {
        for (int i=0; i<ROM.length; i++) ROM[i]=(byte)i;
        Mock mock=new Mock(); ReadOnlyMediaGateway gate=new ReadOnlyMediaGateway(Backend.KAICO_SD,mock);
        check(gate.listDirectory("").get(0).name.equals("Demo & sample.GBC"),"Kaico fixture list");
        check(Arrays.equals(gate.readRom("Demo & sample.GBC"), ROM),"CRC checked ROM bytes");
        mock.rows.clear(); check(gate.listDirectory("").isEmpty(),"fresh no-cache empty listing");
        mock.rows.add(new Entry("Demo & sample.GBC",false,ROM.length));
        mock.absentList=true; reject(()->gate.listDirectory(""),"absent != empty"); mock.absentList=false;
        mock.badCrc=true; reject(()->gate.readRom("Demo & sample.GBC"),"checksum mismatch"); mock.badCrc=false;
        mock.binding=false; reject(()->gate.listDirectory(""),"missing binding"); mock.binding=true;
        reject(()->gate.readRom("../x.gb"),"traversal");
        reject(()->gate.readRom("Demo.sav"),"save route excluded");
        mock.rows.add(new Entry("demo & sample.gbc",false,ROM.length)); reject(()->gate.listDirectory(""),"case collision"); mock.rows.remove(1);
        mock.swapAfterFile=true; reject(()->gate.readRom("Demo & sample.GBC"),"mid-read media swap");
        reject(()->gate.listDirectory(""),"changed epoch");
        Mock internal=new Mock(); internal.backend=Backend.CHROMATIC_INTERNAL_SD;
        reject(()->new ReadOnlyMediaGateway(Backend.KAICO_SD,internal),"internal is not Kaico");
        ReadOnlyMediaGateway internalGate=new ReadOnlyMediaGateway(Backend.CHROMATIC_INTERNAL_SD,internal);
        check(internalGate.backend()==Backend.CHROMATIC_INTERNAL_SD,"upstream remains internal label");
        Mock writable=new Mock(); writable.readonly=false;
        reject(()->new ReadOnlyMediaGateway(Backend.KAICO_SD,writable),"write capability denied");
        Mock physical=new Mock(); physical.fixture=false;
        reject(()->new ReadOnlyMediaGateway(Backend.KAICO_SD,physical),"physical not qualified");
        Mock missing=new Mock(); missing.present=false;
        reject(()->new ReadOnlyMediaGateway(Backend.KAICO_SD,missing),"missing media");
        Mock large=new Mock(); large.rows.set(0,new Entry("Demo & sample.GBC",false,MAX_ROM+1));
        ReadOnlyMediaGateway largeGate=new ReadOnlyMediaGateway(Backend.KAICO_SD,large);
        reject(()->largeGate.readRom("Demo & sample.GBC"),"bounded size");
        check(large.fileCalls==0,"no file read on oversized row");
        System.out.println("PASS "+tests+" checks; fixture only, no network/device");
    }
}
