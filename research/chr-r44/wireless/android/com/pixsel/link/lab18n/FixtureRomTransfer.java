package com.pixsel.link.lab18n;
import java.io.IOException;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.Arrays;
import java.util.zip.CRC32;
import static com.pixsel.link.lab18n.ReadOnlyMediaGateway.*;

/** Host-only composition of exact R43 read wire and separate typed fixture
 * commit callback. No Android permission, socket, URL or physical writer.
 * Commit is not wired into R43's read-only HTTP transport. It must not
 * be connected to a device. */
public final class FixtureRomTransfer {
    @FunctionalInterface public interface FixtureCommit {
        Bound<Boolean> commit(String path, byte[] data, Media expected) throws IOException;
    }
    public static final class Receipt {
        public final long bytes, crc32;
        public final String sha256;
        private Receipt(byte[] data) {
            bytes=data.length; CRC32 crc=new CRC32();crc.update(data);crc32=crc.getValue();
            try {
                byte[] hash=MessageDigest.getInstance("SHA-256").digest(data);
                StringBuilder text=new StringBuilder();
                for(byte b:hash)text.append(String.format(java.util.Locale.ROOT,"%02x",b&255));
                sha256=text.toString();
            }catch(NoSuchAlgorithmException e){throw new AssertionError(e);}
        }
    }
    private final FixtureWifiWire wire; private final ReadOnlyMediaGateway gate;
    private final FixtureCommit commit; private final Media saved; private boolean used;
    public FixtureRomTransfer(FixtureWifiWire wire,FixtureCommit commit) throws IOException {
        if(wire==null||commit==null)throw new IOException("controlled fixture required");
        this.wire=wire;this.commit=commit;saved=wire.media();
        gate=new ReadOnlyMediaGateway(Backend.KAICO_SD,wire);
    }
    private void fresh()throws IOException {
        Media now=wire.media();
        if(!saved.id.equals(now.id)||saved.epoch!=now.epoch||!now.fixture||!now.present)
            throw new IOException("media changed");
    }
    public synchronized Receipt send(String path,byte[] data) throws IOException {
        if(used)throw new IOException("one-shot fixture transfer");
        used=true;
        try {
            if(path==null||!path.matches("GB/[A-Za-z0-9][A-Za-z0-9 _.-]*\\.(?i:gbc?)")||
                    path.length()>255||data==null||data.length==0||data.length>MAX_ROM)
                throw new IOException("fixture ROM only");
            byte[] stable=data.clone(); String name=path.substring(3);
            fresh();
            for(Entry e:gate.listDirectory("GB"))if(e.name.equalsIgnoreCase(name))
                throw new IOException("existing name");
            fresh(); Bound<Boolean> ack=commit.commit(path,stable.clone(),saved);
            if(ack==null||!saved.id.equals(ack.id)||saved.epoch!=ack.epoch||!Boolean.TRUE.equals(ack.data))
                throw new IOException("unverified commit acknowledgement");
            fresh(); byte[] got=gate.readRom(path);fresh();
            if(!Arrays.equals(stable,got))throw new IOException("readback mismatch");
            return new Receipt(got);
        } finally {wire.close();}
    }
}
