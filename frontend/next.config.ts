import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  async rewrites() {
    return [
      // Forward all API calls to the Flask backend
      {
        source: "/api/:path*",
        destination: "http://localhost:5000/api/:path*",
      },
      // Forward image serving requests to Flask
      {
        source: "/images/:path*",
        destination: "http://localhost:5000/images/:path*",
      },
      // Forward YOLO image requests
      {
        source: "/yolo/images/:path*",
        destination: "http://localhost:5000/yolo/images/:path*",
      },
    ];
  },
};

export default nextConfig;
