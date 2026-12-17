import type { NextConfig } from "next";

// On Vercel, vercel.json sends /api/v1 to the Python service before Next.js sees it. In development the
// API runs separately (uvicorn server.main:app --port 8000), so proxy it here.
const API_DEV = process.env.CLINICGUARD_API_DEV ?? "http://127.0.0.1:8000";

const nextConfig: NextConfig = {
  cacheComponents: true,
  partialPrefetching: true,
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
  async rewrites() {
    return process.env.NODE_ENV === "development"
      ? [{ source: "/api/v1/:path*", destination: `${API_DEV}/api/v1/:path*` }]
      : [];
  },
};

export default nextConfig;
