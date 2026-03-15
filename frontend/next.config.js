/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  // Allow Anthropic SDK in browser (needed for direct API calls from frontend)
  webpack: (config) => {
    config.resolve.fallback = {
      ...config.resolve.fallback,
      fs: false,
      net: false,
      tls: false,
    };
    return config;
  },
  // Required for Anthropic SDK streaming in Next.js
  experimental: {
    serverComponentsExternalPackages: [],
  },
};

module.exports = nextConfig;
