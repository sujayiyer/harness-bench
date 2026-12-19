import type { NextConfig } from "next";

// Static export only (SPEC §8). cacheComponents / partialPrefetching are
// unsupported with output: 'export', so they stay off.
const nextConfig: NextConfig = {
  output: "export",
  trailingSlash: true,
  images: { unoptimized: true },
};

export default nextConfig;
