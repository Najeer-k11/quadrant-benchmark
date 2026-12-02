<?php

namespace App\Http\Middleware;

use Closure;
use Illuminate\Http\Request;
use Symfony\Component\HttpFoundation\Response;

/** Inner layer: bearer token check; stores the user in the request attributes. */
class BenchAuth
{
    public function handle(Request $request, Closure $next): Response
    {
        if ($request->header('authorization') !== 'Bearer bench-token') {
            return response()->json(['error' => 'unauthorized'], 401);
        }
        $request->attributes->set('user', 'bench');

        return $next($request);
    }
}
