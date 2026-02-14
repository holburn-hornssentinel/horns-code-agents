/** @type {import('next').NextConfig} */
const nextConfig = {
  // Enable standalone output for Docker
  output: 'standalone',

  // Turbopack configuration for Next.js 16+
  turbopack: {},

  // Allow cross-origin requests from local network in development
  allowedDevOrigins: [
    'localhost:3004',
    '127.0.0.1:3004',
    '0.0.0.0:3004',
    '192.168.1.197:3004',
    '192.168.1.197',
    'http://localhost:3004',
    'http://127.0.0.1:3004',
    'http://0.0.0.0:3004',
    'http://192.168.1.197:3004',
    'http://192.168.1.197',
  ],

  // Exclude native modules from bundling
  serverExternalPackages: [
    '@lancedb/lancedb',
  ],

  // Security headers
  async headers() {
    const cspHeader = `
      default-src 'self';
      script-src 'self' 'unsafe-eval' 'unsafe-inline' https://cdn.mxpnl.com https://static.cloudflareinsights.com blob:;
      style-src 'self' 'unsafe-inline';
      img-src 'self' blob: data: https:;
      font-src 'self' data: https://cdn.jsdelivr.net;
      connect-src 'self' http://localhost:9476 http://agents-api:9476 https://raw.githack.com https://cdn.mxpnl.com https://api-js.mixpanel.com https://raw.githubusercontent.com https://cdn.jsdelivr.net;
      worker-src 'self' blob:;
      child-src 'self' blob:;
      frame-src 'self';
      media-src 'self' blob: data:;
    `.replace(/\s{2,}/g, ' ').trim();

    return [
      {
        source: '/(.*)',
        headers: [
          {
            key: 'Content-Security-Policy',
            value: cspHeader,
          },
          {
            key: 'X-Frame-Options',
            value: 'DENY',
          },
          {
            key: 'X-Content-Type-Options',
            value: 'nosniff',
          },
          {
            key: 'Referrer-Policy',
            value: 'strict-origin-when-cross-origin',
          },
          {
            key: 'Permissions-Policy',
            value: 'camera=(), microphone=(), geolocation=()',
          },
        ],
      },
    ];
  },

  webpack: (config, { isServer }) => {
    if (isServer) {
      // Externalize native modules for server-side builds
      config.externals = config.externals || [];
      config.externals.push({
        '@lancedb/lancedb': 'commonjs @lancedb/lancedb',
      });
    }
    return config;
  },
};

export default nextConfig;
