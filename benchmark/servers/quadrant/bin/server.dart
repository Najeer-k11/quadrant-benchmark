// quadrant_server benchmark target.
//
// Production setup as recommended by the package README: a compiled
// executable (`dart compile exe`) running one QuadrantServer per isolate via
// QuadrantCluster. ENGINE=quadrant selects ServerEngine.quadrant, anything
// else the default dart:io engine.
//
// ignore_for_file: avoid_print
import 'dart:io';

import 'package:quadrant_server/quadrant_server.dart';

var _counter = 0;

Future<Response> plaintext(Request req) async => Response.text('Hello, World!');

Future<Response> json(Request req) async =>
    Response.ok({'message': 'Hello, World!'});

Future<Response> user(Request req) async => Response.ok({'id': req.params['id']});

Future<Response> search(Request req) async => Response.ok({
      'q': req.queryString('q', defaultValue: ''),
      'page': req.queryInt('page', defaultValue: 1),
      'limit': req.queryInt('limit', defaultValue: 10),
    });

Future<Response> echo(Request req) async => Response.ok(req.body);

Future<Response> protected(Request req) async =>
    Response.ok({'ok': true, 'user': req.context['user']});

/// Outer layer: copies x-request-id from the request to the response.
Future<Response> requestIdLayer(Request req, Next next) async {
  final id = req.headers['x-request-id'] ?? 'req-${_counter++}';
  final res = await next();
  return res.copyWith(headers: {...res.headers, 'x-request-id': id});
}

/// Inner layer: bearer-token check, stores the user in the request context.
Future<Response> authLayer(Request req, Next next) async {
  if (req.headers['authorization'] != 'Bearer bench-token') {
    return Response(
      statusCode: 401,
      headers: {'content-type': 'application/json'},
      body: '{"error":"unauthorized"}',
    );
  }
  req.setContext('user', 'bench');
  return next();
}

QuadrantServer build(ServerEngine engine) => QuadrantServer(
      engine: engine,
      routes: [
        Route.get(path: '/plaintext', handler: plaintext),
        Route.get(path: '/json', handler: json),
        Route.get(path: '/users/:id', handler: user),
        Route.get(path: '/search', handler: search),
        Route.post(path: '/echo', handler: echo, middlewares: [bodyParser()]),
        Route.get(
          path: '/middleware',
          handler: protected,
          middlewares: [requestIdLayer, authLayer],
        ),
      ],
    );

Future<void> main() async {
  final port = int.parse(Platform.environment['PORT'] ?? '8080');
  final workers = int.parse(Platform.environment['WORKERS'] ?? '8');
  final useQuadrantEngine = Platform.environment['ENGINE'] == 'quadrant';
  final cluster = await QuadrantCluster.start(
    isolates: workers,
    port: port,
    address: '127.0.0.1',
    build: () =>
        build(useQuadrantEngine ? ServerEngine.quadrant : ServerEngine.dartIo),
  );
  print('quadrant_server listening on ${cluster.port} with $workers isolates '
      '(engine: ${useQuadrantEngine ? 'quadrant' : 'dartIo'})');
}
