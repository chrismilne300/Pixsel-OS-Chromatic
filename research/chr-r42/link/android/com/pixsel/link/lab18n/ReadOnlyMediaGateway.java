package com.pixsel.link.lab18n;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.Collections;
import java.util.HashSet;
import java.util.List;
import java.util.Locale;
import java.util.Set;
import java.util.zip.CRC32;

/**
 * CHR-R42 typed integration seam for the existing Lab18N Android application.
 * No Android permissions, sockets, BLE/HID, writes, or path-to-device mapping.
 * Wire must be an explicitly injected fixture backend. This class is not
 * a real-device client; verified Python fixture exercises pinned WifiTarget
 * methods and these Java types are the application-facing contract.
 */
public final class ReadOnlyMediaGateway {
    public static final int MAX_ROM = 8 * 1024 * 1024;
    public static final int MAX_ROWS = 4096;
    public enum Backend { CHROMATIC_INTERNAL_SD, KAICO_SD }

    public static final class Media {
        public final Backend backend;
        public final String id;
        public final int epoch;
        public final boolean present, readOnly, fixture;
        public Media(Backend backend, String id, int epoch, boolean present,
                     boolean readOnly, boolean fixture) {
            this.backend = backend; this.id = id; this.epoch = epoch;
            this.present = present; this.readOnly = readOnly; this.fixture = fixture;
        }
    }
    public static final class Entry {
        public final String name;
        public final boolean directory;
        public final long size;
        public Entry(String name, boolean directory, long size) {
            this.name = name; this.directory = directory; this.size = size;
        }
    }
    public static final class Checksum {
        public final long crc32, size;
        public Checksum(long crc32, long size) { this.crc32 = crc32; this.size = size; }
    }
    public static final class Bound<T> {
        public final String id;
        public final int epoch;
        public final T data;
        public Bound(String id, int epoch, T data) { this.id=id; this.epoch=epoch; this.data=data; }
    }
    /** Typed result only. Missing media must throw, never return empty list.
     * The caller must implement the proposed media binding headers for Kaico.
     * No mutation functions are present. Bound.id == null, epoch==0 allowed
     * for upstream internal media only (source label, not independent proof).
     */
    public interface Wire {
        Media media() throws IOException;
        Bound<List<Entry>> list(String path, Media expected) throws IOException;
        Bound<byte[]> file(String path, Media expected) throws IOException;
        Bound<Checksum> checksum(String path, Media expected) throws IOException;
    }
    private final Backend backend;
    private final Wire wire;
    private final Media expected;

    public ReadOnlyMediaGateway(Backend backend, Wire wire) throws IOException {
        if (backend == null || wire == null) throw new IOException("explicit fixture backend required");
        this.backend = backend; this.wire = wire;
        this.expected = backend == Backend.KAICO_SD ? verifyMedia(wire.media()) : null;
    }

    public Backend backend() { return backend; }

    private static Media verifyMedia(Media m) throws IOException {
        if (m == null || m.backend != Backend.KAICO_SD || !m.present || !m.readOnly || !m.fixture ||
                m.id == null || !m.id.matches("[A-Za-z0-9_-]{1,64}") || m.epoch <= 0)
            throw new IOException("Kaico read-only fixture unavailable");
        return m;
    }

    private void fresh() throws IOException {
        if (expected == null) return;
        Media now = verifyMedia(wire.media());
        if (!now.id.equals(expected.id) || now.epoch != expected.epoch)
            throw new IOException("fixture media changed");
    }

    private <T> T check(Bound<T> response) throws IOException {
        if (response == null || response.data == null ||
                (expected != null && (!expected.id.equals(response.id) || expected.epoch != response.epoch)))
            throw new IOException("missing/wrong media binding");
        return response.data;
    }

    private static void path(String path, boolean root) throws IOException {
        if (path == null || path.getBytes(StandardCharsets.UTF_8).length > 255)
            throw new IOException("bounded path");
        if (root && path.isEmpty()) return;
        for (int i=0; i<path.length(); ++i)
            if (path.charAt(i)<32 || path.charAt(i)==127 || "\\:*?\"<>|".indexOf(path.charAt(i))>=0)
                throw new IOException("unsafe path");
        for (String part : path.split("/", -1))
            if (part.isEmpty() || part.startsWith(".") || part.endsWith(".") || part.endsWith(" "))
                throw new IOException("unsafe path component");
    }

    public synchronized List<Entry> listDirectory(String path) throws IOException {
        path(path,true); fresh();
        List<Entry> data = check(wire.list(path, expected));
        if (data.size()>MAX_ROWS) throw new IOException("bounded list");
        List<Entry> out = new ArrayList<>();
        Set<String> names = new HashSet<>();
        for (Entry e : data) {
            if (e == null) throw new IOException("missing row");
            path(e.name,false);
            if (e.name.contains("/") || e.size<0 || e.size>0xffffffffL ||
                    (e.directory && e.size!=0) || !names.add(e.name.toLowerCase(Locale.ROOT)))
                throw new IOException("invalid or ambiguous directory metadata");
            out.add(e);
        }
        fresh();
        return Collections.unmodifiableList(out);
    }

    public synchronized byte[] readRom(String path) throws IOException {
        path(path,false);
        String lower = path.toLowerCase(Locale.ROOT);
        if (!lower.endsWith(".gb") && !lower.endsWith(".gbc")) throw new IOException("not a ROM");
        int slash = path.lastIndexOf('/');
        String folder = slash<0 ? "" : path.substring(0,slash);
        String filename = path.substring(slash+1);
        Entry match=null;
        for (Entry e : listDirectory(folder))
            if (!e.directory && e.name.equals(filename)) match=e;
        if (match==null || match.size<=0 || match.size>MAX_ROM) throw new IOException("ROM missing/bounded");
        fresh();
        byte[] b = check(wire.file(path,expected));
        if (b.length!=match.size) throw new IOException("listing size changed");
        byte[] stable=b.clone();
        Checksum cs = check(wire.checksum(path, expected));
        CRC32 crc = new CRC32(); crc.update(stable);
        if (cs.size!=stable.length || cs.crc32!=crc.getValue()) throw new IOException("readback mismatch");
        fresh();
        return stable;
    }
}
