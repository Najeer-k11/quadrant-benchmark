<?php

use App\Http\Middleware\BenchAuth;
use App\Http\Middleware\RequestId;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Route;

Route::get('/plaintext', fn () => response('Hello, World!', 200, ['Content-Type' => 'text/plain; charset=utf-8']));

Route::get('/json', fn () => response()->json(['message' => 'Hello, World!']));

Route::get('/users/{id}', fn (string $id) => response()->json(['id' => $id]));

Route::get('/search', fn (Request $request) => response()->json([
    'q' => (string) $request->query('q', ''),
    'page' => (int) $request->query('page', 1),
    'limit' => (int) $request->query('limit', 10),
]));

Route::post('/echo', fn (Request $request) => response()->json($request->json()->all()));

Route::get('/middleware', fn (Request $request) => response()->json([
    'ok' => true,
    'user' => $request->attributes->get('user'),
]))->middleware([RequestId::class, BenchAuth::class]);
