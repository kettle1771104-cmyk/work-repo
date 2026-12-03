"""Bounded CLI compatibility fixture; never executes user-provided commands."""
import http.server
import json
import pathlib
import platform
import shutil
import subprocess
import tempfile
import threading
import wave

OUT = pathlib.Path("cli-output")
def run(args, *, cwd=None, data=None):
    return subprocess.run(args, cwd=cwd, input=data, text=True, capture_output=True, check=True, timeout=25).stdout.strip()

def require(condition, message):
    if not condition:
        raise ValueError(message)

def main():
    OUT.mkdir(exist_ok=True)
    result = {"schemaVersion":1, "platform":platform.system(), "tools":{}, "checks":{}}
    for tool, flag in [("python3","--version"),("node","--version"),("git","--version"),("curl","--version"),("jq","--version"),("ffmpeg","-version"),("ffprobe","-version")]:
        try:
            result["tools"][tool] = run([tool,flag]).splitlines()[0][:200] if shutil.which(tool) else None
        except (OSError, subprocess.SubprocessError, IndexError):
            result["tools"][tool] = None
    def check(name, fn):
        try:
            result["checks"][name] = {"ok":True, "detail":fn()}
        except (OSError, subprocess.SubprocessError, ValueError, KeyError, IndexError) as exc:
            result["checks"][name] = {"ok":False, "error":type(exc).__name__}
    def json_pipe():
        node = run(["node","-e","process.stdout.write(JSON.stringify({values:[2,3,5]}))"])
        total = json.loads(run(["jq","-c",".values | add"],data=node))
        require(total == 10,"JSON pipeline mismatch")
        return {"sum":total}
    def git_check():
        with tempfile.TemporaryDirectory() as tmp:
            run(["git","init","-q"],cwd=tmp)
            pathlib.Path(tmp,"fixture.txt").write_text("fixture\n",encoding="utf-8")
            run(["git","add","fixture.txt"],cwd=tmp)
            status=run(["git","status","--porcelain"],cwd=tmp)
            require(status=="A  fixture.txt","Git staging mismatch")
            return {"staged":True}
    def curl_check():
        class Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                body=b'{"fixture":true}'
                self.send_response(200); self.send_header("Content-Type","application/json"); self.send_header("Content-Length",str(len(body))); self.end_headers(); self.wfile.write(body)
            def log_message(self,*args):
                pass
        with http.server.ThreadingHTTPServer(("127.0.0.1",0),Handler) as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True); thread.start()
            try:
                raw=run(["curl","--noproxy","*","--fail","--silent","--show-error","--max-time","10",f"http://127.0.0.1:{server.server_port}/"])
                require(json.loads(raw)=={"fixture":True},"HTTP response mismatch")
                return {"fixture":True}
            finally:
                server.shutdown(); thread.join(timeout=5)
    def audio_check():
        with tempfile.TemporaryDirectory() as tmp:
            path=str(pathlib.Path(tmp,"tone.wav"))
            run(["ffmpeg","-nostdin","-v","error","-f","lavfi","-i","sine=frequency=440:sample_rate=16000:duration=0.25","-c:a","pcm_s16le","-ac","1",path])
            info=json.loads(run(["ffprobe","-v","error","-show_entries","stream=codec_name,sample_rate,channels:format=duration","-of","json",path]))
            stream=info["streams"][0]
            duration=float(info["format"]["duration"])
            require(stream["codec_name"]=="pcm_s16le" and int(stream["sample_rate"])==16000 and stream["channels"]==1 and abs(duration-.25)<.001,"ffprobe mismatch")
            with wave.open(path,"rb") as wav:
                require(wav.getnframes()==4000 and wav.getsampwidth()==2 and wav.getframerate()==16000 and wav.getnchannels()==1,"PCM mismatch")
                require(any(wav.readframes(4000)),"Unexpected silence")
            return {"codec":"pcm_s16le","sampleRate":16000,"channels":1,"frames":4000,"durationSeconds":duration}
    for name,fn in [("node-jq-json",json_pipe),("git-stage",git_check),("curl-loopback",curl_check),("ffmpeg-ffprobe-wave",audio_check)]:
        check(name,fn)
    result["ok"]=all(result["tools"].values()) and all(c["ok"] for c in result["checks"].values())
    (OUT/"result.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(result))
    return 0 if result["ok"] else 1

if __name__=="__main__":
    import sys
    if len(sys.argv)!=1:
        raise SystemExit("No arguments accepted")
    raise SystemExit(main())
