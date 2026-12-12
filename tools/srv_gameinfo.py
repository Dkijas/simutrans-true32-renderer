"""srv_gameinfo.py <exe> <rundir> <savegame-name> <port> <out.json> - LAB ONLY, end to end:
start <exe> as a dedicated server on <savegame> (-server <port> -load), connect as a network client over TCP, send the
real NWC_GAMEINFO request (packet header size/version/id + client id + len, little endian, as packet_t/nwc_gameinfo_t
write it), receive the gameinfo file the server sends to clients (the same bytes the server list and the join dialog
read), decode the 64x64 minimap words, and stop ONLY the process started here (its own PID).
Writes {"words": [...4096 uint16...], ...} to <out.json>."""
import bz2, json, os, re, socket, struct, subprocess, sys, time

exe, rundir, save, port, out = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]), sys.argv[5]
env = dict(os.environ)
env["SDL_VIDEODRIVER"] = "dummy"
env.pop("SIMUTRANS_XR32", None)
args = [exe, "-use_workdir", "-objects", "pak", "-server", str(port), "-load", save, "-nosound", "-nomidi", "-singleuser",
        "-lang", "en", "-debug", "2"]
logf = open(out + ".server.log", "wb")
p = subprocess.Popen(args, cwd=rundir, env=env, stdout=logf, stderr=subprocess.STDOUT)
res = {"exe": exe, "pid": p.pid, "args": args}
try:
    t0 = time.time()
    data = None
    while time.time() - t0 < 180:
        if p.poll() is not None:
            raise SystemExit("server exited early rc=%s" % p.returncode)
        try:
            s = socket.create_connection(("127.0.0.1", port), timeout=5)
        except OSError:
            time.sleep(1)
            continue
        s.settimeout(30)
        # NWC_GAMEINFO = 1; header: size, version (NETWORK_VERSION 1), id; then our_client_id, len
        s.sendall(struct.pack("<HHHII", 14, 1, 1, 0, 0))
        buf = b""
        while len(buf) < 6:
            c = s.recv(65536)
            if not c:
                break
            buf += c
        if len(buf) < 6:
            s.close(); time.sleep(1); continue
        size, ver, pid_ = struct.unpack("<HHH", buf[:6])
        while len(buf) < size:
            buf += s.recv(65536)
        cid, flen = struct.unpack("<II", buf[6:14])
        res["reply"] = {"size": size, "version": ver, "id": pid_, "len": flen}
        if flen == 0:
            s.close(); time.sleep(2); continue   # "server busy": still loading
        body = buf[size:]
        while len(body) < flen:
            c = s.recv(65536)
            if not c:
                break
            body += c
        s.close()
        data = body[:flen]
        break
    if data is None:
        raise SystemExit("no gameinfo within 180 s")
    res["file_bytes"] = len(data)
    open(out + ".bin", "wb").write(data)
    xml = bz2.decompress(data) if data[:3] == b"BZh" else data
    txt = xml.decode("latin-1")
    i = txt.index("<gameinfo_t>")
    nums = re.findall(r"<(i32|i16)>(-?\d+)</\1>", txt[i:i + 400000])
    assert nums[0][0] == "i32" and nums[1][0] == "i32", nums[:3]
    words = [int(v) & 0xFFFF for (t, v) in nums[2:2 + 4096]]
    assert len(words) == 4096 and all(t == "i16" for (t, v) in nums[2:2 + 4096])
    res["size_xy"] = [int(nums[0][1]), int(nums[1][1])]
    res["words"] = words
finally:
    if p.poll() is None:
        p.kill()
    p.wait(timeout=30)
    res["server_rc"] = p.returncode
    logf.close()
log = open(out + ".server.log", "rb").read().decode("latin-1")
res["loaded"] = "loaded savegame" in log and "Cannot load" not in log
json.dump(res, open(out, "w"))
if not res["loaded"]:
    raise SystemExit("SAVEGAME NOT LOADED - see " + out + ".server.log")
print("%s: %d words, %d distinct, max %#x, server pid %d stopped" % (os.path.basename(out), len(res.get("words", [])),
      len(set(res.get("words", []))), max(res.get("words", [0])), p.pid))
