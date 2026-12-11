import React from "react";
import { AbsoluteFill, Img, staticFile, useCurrentFrame, useVideoConfig } from "remotion";

type Effect = "rain" | "snow" | "embers" | "dust";

export const CozyRoom: React.FC<{ variant?: number; effect?: Effect }> = ({
  variant = 0,
  effect = "rain"
}) => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const t = frame / durationInFrames;

  // Boucle parfaite (sin/cos sur 2*PI) : lumiere chaude qui respire doucement
  const warmBreath = 0.22 + 0.1 * Math.sin(t * Math.PI * 2) + 0.04 * Math.cos(t * Math.PI * 4);
  const microZoom = 1.015 + 0.006 * Math.sin(t * Math.PI * 2);

  const rainColor = "#dbeafe";
  const emberColor = "#ff9d4d";
  const snowColor = "#f8fafc";

  const count = effect === "rain" ? 260 : effect === "snow" ? 180 : effect === "embers" ? 90 : 0;

  const particles = Array.from({ length: count }, (_, i) => {
    const layer = i % 3;
    return {
      x0: (i * 151.7) % 2100,
      y0: (i * 97.3) % 1200,
      speed: layer === 2 ? 4 : layer === 1 ? 3 : 2,
      size: effect === "rain" ? (layer === 2 ? 2.2 : layer === 1 ? 1.3 : 0.8) : 1.5 + layer * 1.4,
      len: layer === 2 ? 54 : layer === 1 ? 34 : 20,
      opacity: effect === "rain" ? (layer === 2 ? 0.22 : layer === 1 ? 0.28 : 0.16) : 0.25 + layer * 0.12,
      blur: layer === 2 ? "blur(1.5px)" : "none"
    };
  });

  // Poussieres dorees flottant dans la lumiere chaude
  const dust = Array.from({ length: 55 }, (_, i) => ({
    x0: 80 + ((i * 223) % 1760),
    y0: 120 + ((i * 167) % 860),
    r: 1.8 + (i % 3) * 0.9,
    phase: i * 0.85,
    ampX: 16 + (i % 18)
  }));

  return (
    <AbsoluteFill style={{ backgroundColor: "#05070c", overflow: "hidden" }}>
      <Img
        src={staticFile("room.jpg")}
        style={{
          width: "100%",
          height: "100%",
          objectFit: "cover",
          transform: `scale(${microZoom})`,
          filter: "contrast(1.06) saturate(1.12)"
        }}
      />

      {/* Lueur ambree chaude respirante (lampe / bougie / cheminee) */}
      <div
        style={{
          position: "absolute",
          inset: 0,
          background:
            variant % 2 === 0
              ? "radial-gradient(circle at 28% 58%, rgba(255, 166, 77, 0.45) 0%, rgba(255, 120, 40, 0.12) 42%, transparent 74%)"
              : "radial-gradient(circle at 72% 55%, rgba(255, 175, 85, 0.45) 0%, rgba(255, 130, 50, 0.12) 42%, transparent 74%)",
          mixBlendMode: "screen",
          opacity: warmBreath,
          pointerEvents: "none"
        }}
      />

      {/* Pluie / neige / braises en boucle parfaite */}
      {count > 0 && (
        <svg width="1920" height="1080" style={{ position: "absolute", inset: 0, pointerEvents: "none" }}>
          {particles.map((d, i) => {
            const travelY = 1200;
            if (effect === "embers") {
              // braises qui montent
              const y = 1120 - ((d.y0 / 2 + t * travelY * 0.35 * d.speed) % travelY);
              const x = ((d.x0 + Math.sin(t * Math.PI * 2 + i) * 26 + 2100) % 2100) - 90;
              return (
                <circle key={i} cx={x} cy={y} r={d.size * 0.9} fill={emberColor}
                  opacity={d.opacity * 0.9} style={{ filter: "blur(0.8px)" }} />
              );
            }
            if (effect === "snow") {
              const y = ((d.y0 + t * travelY * d.speed * 0.28) % travelY) - 80;
              const x = ((d.x0 + Math.sin(t * Math.PI * 2 + i * 0.7) * 34 + 2100) % 2100) - 90;
              return (
                <circle key={i} cx={x} cy={y} r={d.size} fill={snowColor}
                  opacity={d.opacity} style={{ filter: d.blur }} />
              );
            }
            // pluie
            const y = ((d.y0 + t * travelY * d.speed) % travelY) - 80;
            const x = ((d.x0 - t * 140 * d.speed + 2100) % 2100) - 90;
            return (
              <line
                key={i}
                x1={x}
                y1={y}
                x2={x - d.len * 0.13}
                y2={y + d.len}
                stroke={rainColor}
                strokeWidth={d.size}
                strokeOpacity={d.opacity}
                strokeLinecap="round"
                style={{ filter: d.blur }}
              />
            );
          })}
        </svg>
      )}

      {/* Particules dorees flottant en boucle parfaite */}
      {dust.map((p, idx) => {
        const angle = t * Math.PI * 2 + p.phase;
        const x = p.x0 + Math.cos(angle) * p.ampX;
        const y = p.y0 + Math.sin(angle) * 26;
        const op = 0.18 + 0.35 * (0.5 + 0.5 * Math.sin(t * Math.PI * 4 + p.phase));
        return (
          <div
            key={idx}
            style={{
              position: "absolute",
              left: x,
              top: y,
              width: p.r,
              height: p.r,
              borderRadius: "50%",
              backgroundColor: "#ffd166",
              opacity: op,
              boxShadow: "0 0 10px rgba(255, 180, 80, 0.85)",
              pointerEvents: "none"
            }}
          />
        );
      })}

      {/* Vignettage cinema sombre */}
      <div
        style={{
          position: "absolute",
          inset: 0,
          background: "radial-gradient(circle, transparent 54%, rgba(3, 5, 10, 0.68) 100%)",
          pointerEvents: "none"
        }}
      />
    </AbsoluteFill>
  );
};
