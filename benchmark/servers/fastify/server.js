// Fastify benchmark target: node:cluster with WORKERS processes (default 8),
// logger disabled, no response schemas (framework defaults).
import cluster from 'node:cluster';
import Fastify from 'fastify';

const workers = Number(process.env.WORKERS ?? 8);
const port = Number(process.env.PORT ?? 8080);

if (cluster.isPrimary) {
  for (let i = 0; i < workers; i++) cluster.fork();
  console.log(`fastify listening on ${port} with ${workers} workers`);
} else {
  let counter = 0;
  const app = Fastify({ logger: false });
  app.decorateRequest('user', null);

  const intOr = (v, d) => {
    const n = Number.parseInt(v, 10);
    return Number.isNaN(n) ? d : n;
  };

  // Outer layer: copy x-request-id to the response.
  async function requestId(request, reply) {
    reply.header('x-request-id', request.headers['x-request-id'] ?? `req-${counter++}`);
  }
  // Inner layer: bearer token check; stores the user on the request.
  async function auth(request, reply) {
    if (request.headers.authorization !== 'Bearer bench-token') {
      return reply.code(401).send({ error: 'unauthorized' });
    }
    request.user = 'bench';
  }

  app.get('/plaintext', async (request, reply) => {
    reply.type('text/plain; charset=utf-8');
    return 'Hello, World!';
  });
  app.get('/json', async () => ({ message: 'Hello, World!' }));
  app.get('/users/:id', async (request) => ({ id: request.params.id }));
  app.get('/search', async (request) => ({
    q: request.query.q ?? '',
    page: intOr(request.query.page, 1),
    limit: intOr(request.query.limit, 10),
  }));
  app.post('/echo', async (request) => request.body);
  app.get('/middleware', { onRequest: [requestId, auth] }, async (request) => ({
    ok: true,
    user: request.user,
  }));

  await app.listen({ port, host: '127.0.0.1' });
}
