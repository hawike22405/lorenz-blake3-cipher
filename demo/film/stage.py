"""A GPU stage in design pixels. The background has no access to evidence textures."""

import hashlib
import json
import os
from functools import lru_cache
from pathlib import Path

import moderngl as gl
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from trajectory3 import trajectory

B = Path("build/remaster")
B.mkdir(parents=True, exist_ok=True)
F = Path("film")


def data(name):
    return json.loads(Path(name).read_text())


manifest = data("verification/experiment_manifest.json")
rev = manifest["revision"]
if (
    rev != "b3f3ae854193d0f51bb936c6ab90a4b26f861d0f"
    or manifest["container_sha256"] != "afe7ff440f6dffb973819cdfa8cd378f6b2c274d136d92925a458f33c4a50879"
):
    raise ValueError(
        "This edit is matched to the released capture. Use the capture ZIP and original evidence."
    )
ev = data("captures/events.json")
perf = data("verification/performance_results.json")
auth = data("verification/authentication_results.json")
rec = data("verification/recovery_results.json")
stats = data("analytics/statistics.json")
arc = data("analytics/archive.json")
W, H = 1920, 1080
white = "f3f0e7"
steel = "a6b6c2"
silver = "cfd8df"
cyan = "81d2e2"
green = "69d4a0"
red = "ef7b7f"
black = "10151a"
grey = "505b63"
paper = "e8e6dc"


def rgb(s):
    return tuple(int(s[i : i + 2], 16) / 255 for i in (0, 2, 4))


def ease(t):
    t = min(1, max(0, t))
    return t * t * (3 - 2 * t)


def ramp(x, a, b):
    return ease((x - a) / (b - a))


def mix(a, b, t):
    return a + (b - a) * t


ctx = gl.create_standalone_context(backend="egl", device_index=int(os.getenv("EGL_DEVICE", "0")))
fb = ctx.simple_framebuffer((W, H), components=4)
fb.use()
ctx.enable(gl.BLEND)
ctx.blend_func = gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA
quad = ctx.buffer(np.array([[0, 0], [1, 0], [0, 1], [1, 1]], dtype="f4").tobytes())
vs = """#version 330
in vec2 v;
out vec2 uv;
uniform vec4 rect;
uniform vec3 ang;
void main(){
 uv=v;
 vec2 a=(v-0.5)*rect.zw;
 float q=1.+(a.x*ang.x+a.y*ang.y)/1800.;
 vec2 p=(rect.xy+rect.zw*.5-vec2(960.,540.))*q+mat2(cos(ang.z),sin(ang.z),-sin(ang.z),cos(ang.z))*a;
 gl_Position=vec4(p/vec2(960.,-540.),0.,q);
}
"""
prog = ctx.program(
    vertex_shader=vs,
    fragment_shader="""#version 330
in vec2 uv;
uniform sampler2D tex;
uniform vec4 color,cut;
uniform int kind;
uniform vec4 opts;
out vec4 f;
vec3 ag(int i){
 vec2 cell=vec2(i%8,i/8);
 return texture(tex,(cell+clamp(uv,.008,.992))/vec2(8.,6.)).rrr;
}
void main(){
 if(uv.x<cut.x||uv.x>cut.z||uv.y<cut.y||uv.y>cut.w)discard;
 f=color;
 if(kind==1){f*=texture(tex,uv);}
 if(kind==2){
 float v=clamp(opts.x,0.,1.)*46.999;
 float l=mix(ag(int(v)),ag(int(v)+1),fract(v)).r;
 float n=fract(52.982*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))))-.5;
 f.rgb=vec3(.031,.036,.043)+vec3(.105,.143,.18)*l*opts.y+n*.009;
 }
 if(kind==3){
 vec2 a=(uv-.5)*opts.zw+opts.xy;
 vec2 g=vec2(451.,300.);
 vec2 z=abs(fract(a*g)-.5);
 if(min(a.x,a.y)<0.||max(a.x,a.y)>1.)discard;
 vec3 orig=texture(tex,a).rgb;
 float k=smoothstep(4.,15.,2./opts.z);
 vec3 raw=texelFetch(tex,ivec2(a*g),0).rgb;
 f.rgb=mix(orig,raw,k)*(1.-k*.54*smoothstep(.482,.5,max(z.x,z.y)));
 }
 if(kind==4){f.a*=exp(-4.*dot((uv-.5)*2.,(uv-.5)*2.));}
}
""",
)
vao = ctx.vertex_array(prog, [(quad, "2f", "v")])


def texture(im):
    t = ctx.texture(im.size, 4, im.convert("RGBA").tobytes())
    t.repeat_x = t.repeat_y = False
    return t


light = texture(Image.open(F / "studio.png"))
photo, payload, recovered = images = [
    Image.open("captures/" + s + ".png").convert("RGB") for s in ("input", "payload", "recovered")
]
blob = Path("captures/photo.lrz").read_bytes()
if (
    hashlib.sha256(blob).hexdigest() != manifest["container_sha256"]
    or payload.tobytes() != blob[81:-32]
    or photo.tobytes() != recovered.tobytes()
    or hashlib.sha256(photo.tobytes()).hexdigest() != rec["original_sha256"]
    or photo.getpixel((145, 102)) != (158, 123, 65)
    or not rec["equal"]
):
    raise ValueError("Evidence mismatch. Restore the released capture before rendering.")
ims = list(map(texture, images))
ims[1].filter = gl.NEAREST, gl.NEAREST
ims.extend(texture(b.convert("RGB")) for b in photo.split())


def draw(
    x, y, w, h, c=white, a=1, tx=None, tilt=(0, 0, 0), clip=(0, 0, 1, 1), kind=0, opts=(0, 0, 0, 0)
):
    if a <= 0 or w <= 0 or h <= 0:
        return
    prog["rect"].value = x, y, w, h
    prog["ang"].value = tilt
    prog["cut"].value = clip
    prog["color"].value = (*rgb(c), min(1, a))
    prog["kind"].value = kind or int(tx is not None)
    prog["opts"].value = opts
    (tx or light).use()
    vao.render(mode=gl.TRIANGLE_STRIP)


def background(u, pale=False, gain=1):
    fb.clear(0, 0, 0, 1)
    if pale:
        draw(0, 0, W, H, paper)
    else:
        draw(0, 0, W, H, kind=2, opts=(u, gain, 0, 0))


@lru_cache(None)
def font(sz, weight):
    if weight == 0:
        return ImageFont.truetype(
            os.getenv("MONO_FONT", "/usr/share/fonts/TTF/JetBrainsMonoNerdFont-Regular.ttf"), sz
        )
    f = ImageFont.truetype(os.getenv("INTER_FONT", "/usr/share/fonts/inter/InterVariable.ttf"), sz)
    f.set_variation_by_axes([30, weight])
    return f


@lru_cache(520)
def lettering(s, sz, weight):
    f = font(sz, weight)
    l, t, r, b = f.getbbox(s)
    im = Image.new("RGBA", (r - l + 6, b - t + 6), (255, 255, 255, 0))
    ImageDraw.Draw(im).text((3 - l, 3 - t), s, font=f, fill="white")
    return texture(im)


def title(x, y, s, sz=54, c=white, weight=480, a=1, align=0, maxw=1800, show=1):
    if a <= 0 or show <= 0:
        return
    t = lettering(str(s), sz, weight)
    w = min(t.width, maxw)
    h = t.height * w / t.width
    x -= align * w
    if x < -5 or x + w > 1925:
        raise ValueError((s, x, w))
    draw(x - 3, y - 3, w, h, c, a, t, clip=(0, 0, show, 1))


def mono(x, y, s, sz=29, c=steel, a=1, align=0, maxw=1740, show=1):
    title(x, y, s, sz, c, 0, a, align, maxw, show)


def line(x, y, w, c=steel, a=0.42, h=2):
    draw(x, y, w, h, c, a)


def frame(i, x, y, w, ang=0, a=1, cut=(0, 0, 1, 1), border=True):
    h = w * 300 / 451
    tilt = (ang, -ang * 0.48, ang * 0.036)
    if border:
        draw(x - w * 0.19, y + 0.69 * h, w * 1.4, h * 0.7, "000000", 0.8 * a, kind=4)
        draw(x - 12, y - 12, w + 24, h + 24, "62696c", a, tilt=tilt)
        draw(x - 10, y - 10, w + 20, h + 20, "181c21", a, tilt=tilt)
    draw(x, y, w, h, "ffffff", a, ims[i], tilt, cut)


def corner(x, y, w, h, c=white, a=1):
    for xx in [x, x + w]:
        for yy in [y, y + h]:
            draw(xx if xx == x else xx - 23, yy, 25, 2, c, a)
            draw(xx, yy if yy == y else yy - 23, 2, 25, c, a)


points = np.array(trajectory(rev), "f4")
points[:, 2] -= 26
buf = ctx.buffer(points.tobytes())
curve = ctx.program(
    vertex_shader="""#version 330
in vec3 xyz;
uniform float theta,sc;
uniform vec2 center;
out float depth;
void main(){
 float x=xyz.x*cos(theta)+xyz.y*sin(theta);
 float z=xyz.y*cos(theta)-xyz.x*sin(theta);
 float y=xyz.z*.96+z*.28;
 z=z*.96-xyz.z*.28;
 float q=1.+z/145.;
 gl_Position=vec4(((center-vec2(960,540))*q+vec2(x,-y)*sc)/vec2(960.,-540.),0.,q);
 depth=clamp(.6-z*.018,.1,1.);
}
""",
    geometry_shader="""#version 330
layout(lines) in;
layout(triangle_strip,max_vertices=4) out;
in float depth[];
out float d,edge;
void main(){
 vec2 res=vec2(960,540);
 vec4 a=gl_in[0].gl_Position,b=gl_in[1].gl_Position;
 vec2 dir=normalize((b.xy/b.w-a.xy/a.w)*res);
 vec2 off=vec2(-dir.y,dir.x)*1.8/res;
 for(int j=0;j<2;j++){
  vec4 p=gl_in[j].gl_Position;
  for(int i=-1;i<=1;i+=2){
   d=depth[j];edge=i;gl_Position=p+vec4(i*off*p.w,0,0);EmitVertex();
  }
 }
 EndPrimitive();
}
""",
    fragment_shader="""#version 330
in float d,edge; uniform float alpha;
out vec4 color;
void main(){
 color=vec4(mix(vec3(.19,.35,.47),vec3(.76,.94,.98),d),
 alpha*(1.-smoothstep(.24,.98,abs(edge)))*(.28+.68*d));
}
""",
)
cv = ctx.vertex_array(curve, [(buf, "3f", "xyz")])


def orbit(x, y, s, angle, n=4096, a=1):
    curve["theta"].value = angle
    curve["center"].value = x, y
    curve["alpha"].value = a
    curve["sc"].value = s
    if n > 1:
        cv.render(gl.LINE_STRIP, vertices=min(n, 4096))


def output():
    return fb.read(components=3, alignment=1)


def still():
    return Image.frombytes("RGB", (W, H), output()).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
