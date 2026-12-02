use std::sync::atomic::{AtomicU64, Ordering};

use axum::{
    extract::{Path, Query, Request},
    http::{header::AUTHORIZATION, HeaderValue, StatusCode},
    middleware::{self, Next},
    response::{IntoResponse, Response},
    routing::{get, post},
    Extension, Json, Router,
};
use serde::{Deserialize, Serialize};
use serde_json::{json, Value};

static COUNTER: AtomicU64 = AtomicU64::new(0);

#[derive(Serialize)]
struct Message {
    message: &'static str,
}

#[derive(Deserialize)]
struct SearchParams {
    q: Option<String>,
    page: Option<i64>,
    limit: Option<i64>,
}

#[derive(Clone)]
struct User(&'static str);

async fn plaintext() -> &'static str {
    "Hello, World!"
}

async fn json_handler() -> Json<Message> {
    Json(Message { message: "Hello, World!" })
}

async fn user(Path(id): Path<String>) -> Json<Value> {
    Json(json!({ "id": id }))
}

async fn search(Query(p): Query<SearchParams>) -> Json<Value> {
    Json(json!({
        "q": p.q.unwrap_or_default(),
        "page": p.page.unwrap_or(1),
        "limit": p.limit.unwrap_or(10),
    }))
}

async fn echo(Json(body): Json<Value>) -> Json<Value> {
    Json(body)
}

async fn protected(Extension(user): Extension<User>) -> Json<Value> {
    Json(json!({ "ok": true, "user": user.0 }))
}

async fn request_id(req: Request, next: Next) -> Response {
    let id = req.headers().get("x-request-id").cloned();
    let mut res = next.run(req).await;
    let id = id.unwrap_or_else(|| {
        let n = COUNTER.fetch_add(1, Ordering::Relaxed);
        HeaderValue::from_str(&format!("req-{n}")).unwrap()
    });
    res.headers_mut().insert("x-request-id", id);
    res
}

async fn auth(mut req: Request, next: Next) -> Response {
    let ok = req
        .headers()
        .get(AUTHORIZATION)
        .map(|v| v == "Bearer bench-token")
        .unwrap_or(false);
    if !ok {
        return (StatusCode::UNAUTHORIZED, Json(json!({ "error": "unauthorized" }))).into_response();
    }
    req.extensions_mut().insert(User("bench"));
    next.run(req).await
}

fn main() {
    let workers: usize = std::env::var("WORKERS").ok().and_then(|v| v.parse().ok()).unwrap_or(8);
    let port = std::env::var("PORT").unwrap_or_else(|_| "8080".into());
    tokio::runtime::Builder::new_multi_thread()
        .worker_threads(workers)
        .enable_all()
        .build()
        .unwrap()
        .block_on(async move {
            let guarded = Router::new()
                .route("/middleware", get(protected))
                .route_layer(middleware::from_fn(auth))
                .route_layer(middleware::from_fn(request_id));
            let app = Router::new()
                .route("/plaintext", get(plaintext))
                .route("/json", get(json_handler))
                .route("/users/{id}", get(user))
                .route("/search", get(search))
                .route("/echo", post(echo))
                .merge(guarded);
            let listener = tokio::net::TcpListener::bind(format!("127.0.0.1:{port}")).await.unwrap();
            println!("axum listening on {port} with {workers} workers");
            axum::serve(listener, app).await.unwrap();
        });
}
