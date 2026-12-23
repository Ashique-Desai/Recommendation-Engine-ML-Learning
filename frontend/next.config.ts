import type { NextConfig } from "next";

// `output: "export"` builds a fully static site into ./out — it can be served
// from any free CDN (Vercel, Netlify, Cloudflare Pages, GitHub Pages).
// All data comes from the FastAPI backend at runtime (NEXT_PUBLIC_API_URL).
const nextConfig: NextConfig = {
  output: "export",
  images: { unoptimized: true },
};

export default nextConfig;
