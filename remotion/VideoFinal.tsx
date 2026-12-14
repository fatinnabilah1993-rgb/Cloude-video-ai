import React from "react";
import {
  AbsoluteFill,
  Audio,
  Img,
  OffthreadVideo,
  Sequence,
  continueRender,
  delayRender,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import captions from "../public/final/captions.json";
import brightness from "../public/final/brightness.json";

// The BFF Beauty Bar — Reels "Lift Up Muka" versi 4K + face tracking (9:16)
const FPS = 30;
const BASE_DUR = captions.duration; // saat video utama
export const OUTRO_EXTRA = 2.8; // saat tambahan selepas suara habis
export const FINAL_TOTAL_FRAMES = Math.round((BASE_DUR + OUTRO_EXTRA) * FPS);

const BLUSH = "#F6B8C8";
const ROSE = "#C98A9B";
const CREAM = "#FBF4F0";
const INK = "#2B1E22";
const SANS = "Montserrat, sans-serif";
const SERIF = "PlayfairItalic, serif";

const segStarts: number[] = captions.segStarts;
type Word = { w: string; s: number; e: number; seg: number };
const words: Word[] = captions.words as Word[];

const OUTRO_START = words.find((w) => w.w.toLowerCase() === "jangan")!.s; // "Jangan lupa cari BFF"
const BROLL_START = 0.85;
const BROLL_END = 2.6;
const BEHIND_AT = 30; // frame selepas tajuk muncul, tajuk masuk ke belakang kepala

// ---------- font ----------
const useFonts = () => {
  const [handle] = React.useState(() => delayRender("fonts"));
  React.useEffect(() => {
    const faces = [
      new FontFace("Montserrat", `url(${staticFile("fonts/Montserrat.ttf")})`, { weight: "100 900" }),
      new FontFace("PlayfairItalic", `url(${staticFile("fonts/PlayfairItalic.ttf")})`, {
        weight: "400 900",
        style: "normal",
      }),
    ];
    Promise.all(faces.map((f) => f.load())).then((loaded) => {
      loaded.forEach((f) => document.fonts.add(f));
      continueRender(handle);
    });
  }, [handle]);
};

// ---------- caption chunks (2–3 perkataan) ----------
type Chunk = { words: Word[]; s: number; e: number };
const chunks: Chunk[] = (() => {
  const out: Chunk[] = [];
  let cur: Word[] = [];
  const push = () => {
    if (cur.length) out.push({ words: cur, s: cur[0].s, e: cur[cur.length - 1].e });
    cur = [];
  };
  words.forEach((w, i) => {
    const prev = words[i - 1];
    if (cur.length && (cur.length >= 3 || w.seg !== prev.seg || w.s - prev.e > 0.35)) push();
    cur.push(w);
    if (/[.?!,]$/.test(w.w)) push();
  });
  push();
  // sambung paparan sampai chunk seterusnya (elak kelip)
  out.forEach((c, i) => {
    const next = out[i + 1];
    c.e = next ? Math.min(next.s, c.e + 0.6) : c.e + 0.4;
  });
  return out;
})();

const Captions: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;
  if (t >= OUTRO_START) return null;
  const c = chunks.find((ch) => t >= ch.s && t < ch.e);
  if (!c) return null;
  const local = frame - Math.round(c.s * fps);
  const pop = spring({ frame: local, fps, config: { damping: 14, stiffness: 220, mass: 0.6 } });
  return (
    <AbsoluteFill style={{ justifyContent: "flex-start", alignItems: "center", top: 1330 }}>
      <div
        style={{
          transform: `scale(${interpolate(pop, [0, 1], [0.82, 1])}) translateY(${interpolate(pop, [0, 1], [18, 0])}px)`,
          opacity: interpolate(pop, [0, 1], [0, 1]),
          maxWidth: 900,
          textAlign: "center",
          fontFamily: SANS,
          fontWeight: 800,
          fontSize: 74,
          lineHeight: 1.12,
          letterSpacing: 1,
          textTransform: "uppercase",
          WebkitTextStroke: "11px black",
          paintOrder: "stroke fill",
          textShadow: "0 6px 16px rgba(0,0,0,0.35)",
        }}
      >
        {c.words.map((w, i) => {
          const active = t >= w.s - 0.03;
          const speaking = t >= w.s - 0.03 && t < w.e + 0.05;
          return (
            <span
              key={i}
              style={{
                color: speaking ? BLUSH : "white",
                opacity: active ? 1 : 0.92,
                display: "inline-block",
                margin: "0 12px",
                transform: speaking ? "scale(1.06)" : "scale(1)",
              }}
            >
              {w.w.replace(/[.,?!]$/, w.w.endsWith("?") ? "?" : "")}
            </span>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};

// ---------- tajuk seksyen ----------
const Pop: React.FC<{ delay?: number; children: React.ReactNode; style?: React.CSSProperties }> = ({
  delay = 0,
  children,
  style,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const p = spring({ frame: frame - delay, fps, config: { damping: 13, stiffness: 160 } });
  return (
    <div
      style={{
        opacity: interpolate(p, [0, 1], [0, 1]),
        transform: `translateY(${interpolate(p, [0, 1], [40, 0])}px) scale(${interpolate(p, [0, 1], [0.9, 1])})`,
        ...style,
      }}
    >
      {children}
    </div>
  );
};

const shadow = "0 4px 22px rgba(40,10,25,0.5)";

const Hook: React.FC = () => (
  <AbsoluteFill style={{ alignItems: "center", top: 150 }}>
    <Pop>
      <div style={{ fontFamily: SERIF, fontSize: 78, color: "white", textShadow: shadow }}>Satu pelanggan,</div>
    </Pop>
    <Pop delay={8}>
      <div
        style={{
          fontFamily: SANS,
          fontWeight: 900,
          fontSize: 132,
          color: "white",
          letterSpacing: 2,
          lineHeight: 1,
          textShadow: shadow,
        }}
      >
        SATU TRAY
      </div>
    </Pop>
    <Pop delay={16}>
      <div
        style={{
          marginTop: 18,
          background: BLUSH,
          color: INK,
          fontFamily: SANS,
          fontWeight: 700,
          fontSize: 40,
          padding: "10px 30px",
          borderRadius: 60,
          letterSpacing: 3,
        }}
      >
        LIFT UP MUKA ✨
      </div>
    </Pop>
  </AbsoluteFill>
);

const Problem: React.FC<{ chips: { text: string; at: number }[] }> = ({ chips }) => (
  <AbsoluteFill style={{ alignItems: "center", top: 170 }}>
    <Pop>
      <div style={{ fontFamily: SERIF, fontSize: 86, color: "white", textShadow: shadow }}>Masalahnya?</div>
    </Pop>
    <div style={{ display: "flex", gap: 20, marginTop: 20 }}>
      {chips.map((c, i) => (
        <Pop key={i} delay={c.at}>
          <div
            style={{
              background: "rgba(251,244,240,0.92)",
              color: INK,
              fontFamily: SANS,
              fontWeight: 700,
              fontSize: 38,
              padding: "12px 28px",
              borderRadius: 60,
              boxShadow: "0 6px 20px rgba(0,0,0,0.2)",
            }}
          >
            {c.text}
          </div>
        </Pop>
      ))}
    </div>
  </AbsoluteFill>
);

// Tajuk rawatan: muncul di depan sekejap, kemudian lapisan subjek (PersonOver) menutupnya,
// jadi tulisan nampak berada di belakang kepala dan muka tidak tertutup.
const Step: React.FC<{ n: string; title: string; sub: string }> = ({ n, title, sub }) => {
  const frame = useCurrentFrame();
  const back = interpolate(frame, [BEHIND_AT, BEHIND_AT + 10], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  return (
    <AbsoluteFill style={{ alignItems: "center", top: 150, transform: `scale(${1 - 0.05 * back})`, transformOrigin: "50% 22%" }}>
      <Pop>
        <div
          style={{
            width: 92,
            height: 92,
            borderRadius: "50%",
            background: BLUSH,
            color: INK,
            fontFamily: SERIF,
            fontSize: 50,
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            boxShadow: "0 8px 26px rgba(201,138,155,0.6)",
          }}
        >
          {n}
        </div>
      </Pop>
      <Pop delay={4}>
        <div style={{ marginTop: 6, fontFamily: SERIF, fontSize: 58, color: "white", textShadow: shadow }}>{sub}</div>
      </Pop>
      <Pop delay={8}>
        <div
          style={{
            marginTop: -4,
            fontFamily: SANS,
            fontWeight: 900,
            fontSize: title.length > 10 ? 132 : 156,
            color: "white",
            letterSpacing: 3,
            lineHeight: 1,
            textShadow: shadow,
            textAlign: "center",
            whiteSpace: "nowrap",
          }}
        >
          {title}
        </div>
      </Pop>
    </AbsoluteFill>
  );
};

// ---------- watermark ----------
const smoothBright = (arr: number[], t: number) => {
  // purata ±0.6 saat supaya logo tak berkelip
  const i = Math.round(t * 5);
  const sl = arr.slice(Math.max(0, i - 3), Math.min(arr.length, i + 4));
  return sl.length ? sl.reduce((a, b) => a + b, 0) / sl.length : 130;
};

const Watermark: React.FC = () => {
  const frame = useCurrentFrame();
  const t = frame / FPS;
  const inBroll = t >= BROLL_START && t < BROLL_END;
  const y = inBroll
    ? smoothBright(brightness["broll-tray"], t - BROLL_START)
    : smoothBright(brightness.base, t);
  // latar gelap (< ~105) -> logo putih
  const white = inBroll ? 1 : interpolate(y, [100, 115], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const fadeOut = interpolate(t, [OUTRO_START, OUTRO_START + 0.4], [1, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const fadeIn = interpolate(frame, [0, 10], [0, 1], { extrapolateRight: "clamp" });
  const style: React.CSSProperties = { position: "absolute", top: 0, left: 0, width: 170, height: 170 };
  return (
    <div style={{ position: "absolute", top: 48, right: 44, width: 170, height: 170, opacity: 0.7 * fadeOut * fadeIn }}>
      <Img src={staticFile("final/logo-bff.png")} style={{ ...style, opacity: 1 - white }} />
      <Img src={staticFile("final/logo-bff-putih.png")} style={{ ...style, opacity: white }} />
    </div>
  );
};

// ---------- penutup ----------
const Outro: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const bg = interpolate(frame, [0, 12], [0, 1], { extrapolateRight: "clamp" });
  const logo = spring({ frame: frame - 6, fps, config: { damping: 15, stiffness: 120 } });
  return (
    <AbsoluteFill>
      <AbsoluteFill style={{ background: CREAM, opacity: bg * 0.94 }} />
      <AbsoluteFill style={{ alignItems: "center", justifyContent: "center", flexDirection: "column" }}>
        <Img
          src={staticFile("final/logo-bff.png")}
          style={{
            width: 600,
            height: 600,
            opacity: logo,
            transform: `scale(${interpolate(logo, [0, 1], [0.85, 1])})`,
          }}
        />
        <Pop delay={18}>
          <div style={{ fontFamily: SERIF, fontSize: 66, color: INK, marginTop: 40, textAlign: "center" }}>
            Nak muka nampak lebih terangkat?
          </div>
        </Pop>
        <Pop delay={28}>
          <div
            style={{
              marginTop: 36,
              background: ROSE,
              color: "white",
              fontFamily: SANS,
              fontWeight: 800,
              fontSize: 46,
              letterSpacing: 2,
              padding: "24px 56px",
              borderRadius: 80,
              boxShadow: "0 10px 30px rgba(201,138,155,0.5)",
            }}
          >
            DM KAMI UNTUK KONSULTASI
          </div>
        </Pop>
        <Pop delay={38}>
          <div
            style={{
              marginTop: 34,
              fontFamily: SANS,
              fontWeight: 600,
              fontSize: 34,
              letterSpacing: 8,
              color: ROSE,
            }}
          >
            THE BFF BEAUTY BAR
          </div>
        </Pop>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

// ---------- flash transisi ----------
const Flash: React.FC = () => {
  const frame = useCurrentFrame();
  const o = interpolate(frame, [0, 2, 8], [0, 0.55, 0], { extrapolateRight: "clamp" });
  return <AbsoluteFill style={{ background: "#fff3f6", opacity: o }} />;
};

// ---------- video utama dengan zum selang-seli ----------
const MainVideo: React.FC<{ src?: string; transparent?: boolean }> = ({ src = "final/base.mp4", transparent = false }) => {
  const frame = useCurrentFrame();
  const t = frame / FPS;
  let seg = 0;
  segStarts.forEach((s, i) => {
    if (t >= s) seg = i;
  });
  const segStart = segStarts[seg];
  const segEnd = segStarts[seg + 1] ?? BASE_DUR;
  const push = interpolate(t, [segStart, segEnd], [0, 0.025]);
  const outroBlur = interpolate(t, [OUTRO_START, OUTRO_START + 0.5], [0, 14], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  return (
    <AbsoluteFill style={{ overflow: "hidden" }}>
      <OffthreadVideo
        src={staticFile(src)}
        transparent={transparent}
        muted={transparent}
        style={{
          width: "100%",
          height: "100%",
          transform: `scale(${1 + push})`,
          transformOrigin: "50% 35%",
          filter: outroBlur > 0 ? `blur(${outroBlur}px)` : undefined,
        }}
      />
    </AbsoluteFill>
  );
};

// ---------- lapisan subjek (latar lutsinar) ----------
const PersonOver: React.FC<{ from: number; cuts: number[]; jumpCuts: number[] }> = ({ from, cuts, jumpCuts }) => {
  const frame = useCurrentFrame(); // frame tempatan dalam Sequence
  const o = interpolate(frame, [BEHIND_AT, BEHIND_AT + 8], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  if (o <= 0) return null;
  return (
    <AbsoluteFill style={{ opacity: o }}>
      <Sequence from={-from} layout="none">
        <Whip cuts={cuts} jumpCuts={jumpCuts}>
          <MainVideo src="final/person.webm" transparent />
        </Whip>
      </Sequence>
    </AbsoluteFill>
  );
};

// ---------- transisi "zoom whip" (zum + blur + pusing sedikit) ----------
const IN = 0.17; // saat sebelum potongan
const OUT = 0.3; // saat selepas potongan
const ease = (x: number) => x * x * (3 - 2 * x);
const whipAt = (t: number, cuts: number[], jumpCuts: number[]) => {
  for (const b of cuts) {
    const d = t - b;
    if (d >= -IN && d < 0) {
      const p = ease((d + IN) / IN);
      return { scale: 1 + 0.32 * p, blur: 22 * p, rot: 2.5 * p, shiftY: -60 * p };
    }
    if (d >= 0 && d < OUT) {
      const q = ease(1 - d / OUT);
      return { scale: 1 + 0.32 * q, blur: 22 * q, rot: -2.5 * q, shiftY: 60 * q };
    }
  }
  for (const b of jumpCuts) {
    const d = t - b;
    if (d >= 0 && d < 0.2) {
      const q = ease(1 - d / 0.2);
      return { scale: 1 + 0.06 * q, blur: 0, rot: 0, shiftY: 0 }; // punch kecil pada jump cut
    }
  }
  return { scale: 1, blur: 0, rot: 0, shiftY: 0 };
};

const Whip: React.FC<{ cuts: number[]; jumpCuts: number[]; children: React.ReactNode }> = ({
  cuts,
  jumpCuts,
  children,
}) => {
  const frame = useCurrentFrame();
  const w = whipAt(frame / FPS, cuts, jumpCuts);
  return (
    <AbsoluteFill
      style={{
        transform: `translateY(${w.shiftY}px) scale(${w.scale}) rotate(${w.rot}deg)`,
        filter: w.blur > 0.3 ? `blur(${w.blur}px)` : undefined,
      }}
    >
      {children}
    </AbsoluteFill>
  );
};

const sec = (s: number) => Math.round(s * FPS);
const seq = (a: number, b: number) => ({ from: sec(a), durationInFrames: sec(b) - sec(a) });
const at = (word: string, after = 0) => words.find((w) => w.w.startsWith(word) && w.s >= after)!.s;

export const VideoFinal: React.FC = () => {
  useFonts();
  const S = segStarts;
  const SECTIONS = [S[1], S[3], S[5], S[7], S[9], S[10], S[12]];
  const TRANSITIONS = [BROLL_START, BROLL_END, ...SECTIONS];
  const JUMP_CUTS = S.slice(1).filter((x) => !SECTIONS.includes(x));
  const STEPS = [S[3], S[5], S[7], S[9], S[10]];
  const STEP_ENDS = [S[5], S[7], S[9], S[10], S[12]];
  const vignette = "radial-gradient(ellipse at 50% 45%, rgba(0,0,0,0) 55%, rgba(30,10,20,0.35) 100%)";
  const topShade = "linear-gradient(180deg, rgba(30,12,20,0.45) 0%, rgba(30,12,20,0) 32%)";
  return (
    <AbsoluteFill style={{ background: "black" }}>
      <Whip cuts={[...TRANSITIONS, OUTRO_START]} jumpCuts={JUMP_CUTS}>
        <MainVideo />
        <Sequence {...seq(BROLL_START, BROLL_END)}>
          <OffthreadVideo src={staticFile("final/broll-tray.mp4")} muted style={{ width: "100%", height: "100%" }} />
        </Sequence>
      </Whip>
      {/* Tajuk */}
      <Sequence {...seq(0, S[1])}>
        <Hook />
      </Sequence>
      <Sequence {...seq(S[1], S[3])}>
        <Problem
          chips={[
            { text: "Kulit sagging", at: sec(at("sagging") - S[1]) },
            { text: "Temple cengkung", at: sec(at("cengkung") - S[1]) },
          ]}
        />
      </Sequence>
      <Sequence {...seq(S[3], S[5])}>
        <Step n="01" title="THREAD LIFT" sub="benang PCL" />
      </Sequence>
      <Sequence {...seq(S[5], S[7])}>
        <Step n="02" title="TEMPLE FILLER" sub="isi bahagian cengkung" />
      </Sequence>
      <Sequence {...seq(S[7], S[9])}>
        <Step n="03" title="BOTOX" sub="bahagian dahi" />
      </Sequence>
      <Sequence {...seq(S[9], S[10])}>
        <Step n="04" title="JAW TOX" sub="rahang lebih ramping" />
      </Sequence>
      <Sequence {...seq(S[10], S[12])}>
        <Step n="05" title="FAT BURNER" sub="muka nampak lebih kecil" />
      </Sequence>
      <Sequence {...seq(S[12], OUTRO_START)}>
        <AbsoluteFill style={{ alignItems: "center", top: 180 }}>
          <Pop>
            <div style={{ fontFamily: SERIF, fontSize: 92, color: "white", textShadow: shadow, textAlign: "center" }}>
              Semua dalam
            </div>
          </Pop>
          <Pop delay={7}>
            <div style={{ fontFamily: SANS, fontWeight: 900, fontSize: 120, color: "white", textShadow: shadow }}>
              1 TRAY
            </div>
          </Pop>
        </AbsoluteFill>
      </Sequence>

      {/* subjek di atas tajuk rawatan = tajuk di belakang kepala */}
      {STEPS.map((st, i) => (
        <Sequence key={`p${st}`} {...seq(st, STEP_ENDS[i])}>
          <PersonOver from={sec(st)} cuts={[...TRANSITIONS, OUTRO_START]} jumpCuts={JUMP_CUTS} />
        </Sequence>
      ))}
      <AbsoluteFill style={{ background: vignette }} />
      <AbsoluteFill style={{ background: topShade }} />

      <Captions />
      <Watermark />

      {/* flash transisi pada setiap seksyen baru */}
      {SECTIONS.map((s) => (
        <Sequence key={s} from={sec(s) - 1} durationInFrames={10}>
          <Flash />
        </Sequence>
      ))}

      <Sequence from={sec(OUTRO_START)}>
        <Outro />
      </Sequence>

      {/* desiran lembut pada setiap transisi + penutup */}
      {[...TRANSITIONS, OUTRO_START].map((b) => (
        <Sequence key={`w${b}`} from={Math.max(0, sec(b - 0.4))} durationInFrames={sec(0.8)}>
          <Audio src={staticFile("final/soft-swoosh.wav")} volume={0.3} />
        </Sequence>
      ))}
      {/* loceng lembut bila tajuk rawatan muncul */}
      {STEPS.map((st) => (
        <Sequence key={`c${st}`} from={sec(st) + 4} durationInFrames={sec(1.4)}>
          <Audio src={staticFile("final/soft-chime.wav")} volume={0.22} />
        </Sequence>
      ))}
      <Sequence from={sec(OUTRO_START + 0.2)} durationInFrames={sec(1.6)}>
        <Audio src={staticFile("final/soft-sparkle.wav")} volume={0.3} />
      </Sequence>
      <Audio src={staticFile("final/music.wav")} volume={(f) => interpolate(f / FPS, [BASE_DUR - 0.4, BASE_DUR + 0.3], [0.16, 0.5], { extrapolateLeft: "clamp", extrapolateRight: "clamp" })} />
    </AbsoluteFill>
  );
};
