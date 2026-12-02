# Benchmark endpoint specification

Every server implements exactly these endpoints, listens on `127.0.0.1:$PORT`
(default `8080`), and is started in its framework's production mode with
**8 workers / threads / isolates** (the runner pins every server to the same
8 logical CPUs with `taskset`). No server logs requests.

| Scenario   | Request                                                      | Response (200)                                                     |
|------------|--------------------------------------------------------------|--------------------------------------------------------------------|
| plaintext  | `GET /plaintext`                                             | `Hello, World!` — `text/plain; charset=utf-8`                      |
| json       | `GET /json`                                                  | `{"message":"Hello, World!"}`                                      |
| params     | `GET /users/12345`                                           | `{"id":"12345"}` (path param, returned as string)                  |
| query      | `GET /search?q=benchmark&page=3&limit=25`                    | `{"q":"benchmark","page":3,"limit":25}` (page/limit parsed as int, defaults 1 / 10) |
| body       | `POST /echo` with `payload.json` (`application/json`, 220 B) | the parsed body re-serialised (generic map/dict/Value, no typed model) |
| middleware | `GET /middleware` with `x-request-id: bench-42` and `authorization: Bearer bench-token` | `{"ok":true,"user":"bench"}` plus response header `x-request-id: bench-42` |

The `/middleware` route runs two **route-scoped** middleware layers, written
with each framework's idiomatic mechanism:

1. **request-id** (outer): copies `x-request-id` from the request to the
   response (generates `req-<counter>` if absent).
2. **auth** (inner): requires `authorization: Bearer bench-token`, otherwise
   answers `401 {"error":"unauthorized"}`; on success stores `user = "bench"` in
   the request context, which the handler reads back.

| Framework       | Middleware mechanism used                                  |
|-----------------|------------------------------------------------------------|
| quadrant_server | `Route(middlewares: [requestId, auth])`, `req.setContext` |
| Axum            | `route_layer(middleware::from_fn(..))`, request extensions |
| Rocket          | request guards + `#[derive(Responder)]` header (Rocket has no per-route middleware; fairings are global) |
| Fastify         | route-level `onRequest` hooks, request decoration          |
| Gin             | route group `Use(..)`, `c.Set`                             |
| FastAPI         | route `Depends(..)` dependencies (FastAPI middleware is global-only) |
| Laravel         | route middleware classes, `$request->attributes`           |
