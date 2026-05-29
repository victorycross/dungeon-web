"use client";

import dynamic from "next/dynamic";

const Terminal = dynamic(() => import("./terminal"), {
  ssr: false,
  loading: () => (
    <div className="min-h-dvh flex items-center justify-center bg-black text-emerald-300 font-mono text-sm">
      booting dungeon…
    </div>
  ),
});

export default function Home() {
  return <Terminal />;
}
