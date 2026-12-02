<?php

namespace App\Http\Middleware;

use Closure;
use Illuminate\Http\Request;
use Symfony\Component\HttpFoundation\Response;

/** Outer layer: copies x-request-id from the request to the response. */
class RequestId
{
    private static int $counter = 0;

    public function handle(Request $request, Closure $next): Response
    {
        $id = $request->header('x-request-id') ?? 'req-'.(self::$counter++);
        $response = $next($request);
        $response->headers->set('x-request-id', $id);

        return $response;
    }
}
