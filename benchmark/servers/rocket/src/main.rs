#[macro_use]
extern crate rocket;

use std::sync::atomic::{AtomicU64, Ordering};

use rocket::http::{Header, Status};
use rocket::request::{FromRequest, Outcome, Request};
use rocket::serde::json::{json, Json, Value};
use serde::Serialize;

static COUNTER: AtomicU64 = AtomicU64::new(0);

#[derive(Serialize)]
struct Message {
    message: &'static str,
}

#[get("/plaintext")]
fn plaintext() -> &'static str {
    "Hello, World!"
}

#[get("/json")]
fn json_handler() -> Json<Message> {
    Json(Message { message: "Hello, World!" })
}

#[get("/users/<id>")]
fn user(id: &str) -> Value {
    json!({ "id": id })
}

#[get("/search?<q>&<page>&<limit>")]
fn search(q: Option<&str>, page: Option<i64>, limit: Option<i64>) -> Value {
    json!({ "q": q.unwrap_or(""), "page": page.unwrap_or(1), "limit": limit.unwrap_or(10) })
}

#[post("/echo", format = "json", data = "<body>")]
fn echo(body: Json<Value>) -> Value {
    body.into_inner()
}

// Rocket has no per-route middleware (fairings are global), so the two
// layers are request guards; the response header comes from a Responder.
struct RequestId(String);

#[rocket::async_trait]
impl<'r> FromRequest<'r> for RequestId {
    type Error = ();
    async fn from_request(req: &'r Request<'_>) -> Outcome<Self, ()> {
        let id = match req.headers().get_one("x-request-id") {
            Some(v) => v.to_string(),
            None => format!("req-{}", COUNTER.fetch_add(1, Ordering::Relaxed)),
        };
        Outcome::Success(RequestId(id))
    }
}

struct User(&'static str);

#[rocket::async_trait]
impl<'r> FromRequest<'r> for User {
    type Error = ();
    async fn from_request(req: &'r Request<'_>) -> Outcome<Self, ()> {
        match req.headers().get_one("authorization") {
            Some("Bearer bench-token") => Outcome::Success(User("bench")),
            _ => Outcome::Error((Status::Unauthorized, ())),
        }
    }
}

#[derive(Responder)]
struct WithRequestId {
    inner: Value,
    request_id: Header<'static>,
}

#[get("/middleware")]
fn protected(rid: RequestId, user: User) -> WithRequestId {
    WithRequestId {
        inner: json!({ "ok": true, "user": user.0 }),
        request_id: Header::new("x-request-id", rid.0),
    }
}

#[catch(401)]
fn unauthorized() -> Value {
    json!({ "error": "unauthorized" })
}

#[launch]
fn rocket() -> _ {
    rocket::build()
        .mount("/", routes![plaintext, json_handler, user, search, echo, protected])
        .register("/", catchers![unauthorized])
}
