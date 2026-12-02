package main

import (
	"fmt"
	"net/http"
	"os"
	"runtime"
	"strconv"
	"sync/atomic"

	"github.com/gin-gonic/gin"
)

var counter atomic.Uint64

// requestID (outer layer) copies x-request-id from the request to the response.
func requestID(c *gin.Context) {
	id := c.GetHeader("x-request-id")
	if id == "" {
		id = fmt.Sprintf("req-%d", counter.Add(1)-1)
	}
	c.Header("x-request-id", id)
	c.Next()
}

// auth (inner layer) checks the bearer token and stores the user in the context.
func auth(c *gin.Context) {
	if c.GetHeader("authorization") != "Bearer bench-token" {
		c.AbortWithStatusJSON(http.StatusUnauthorized, gin.H{"error": "unauthorized"})
		return
	}
	c.Set("user", "bench")
	c.Next()
}

func intOr(s string, def int) int {
	if v, err := strconv.Atoi(s); err == nil {
		return v
	}
	return def
}

func main() {
	gin.SetMode(gin.ReleaseMode)
	if w, err := strconv.Atoi(os.Getenv("WORKERS")); err == nil {
		runtime.GOMAXPROCS(w)
	}
	port := os.Getenv("PORT")
	if port == "" {
		port = "8080"
	}

	r := gin.New()
	r.Use(gin.Recovery())

	r.GET("/plaintext", func(c *gin.Context) { c.String(http.StatusOK, "Hello, World!") })
	r.GET("/json", func(c *gin.Context) { c.JSON(http.StatusOK, gin.H{"message": "Hello, World!"}) })
	r.GET("/users/:id", func(c *gin.Context) { c.JSON(http.StatusOK, gin.H{"id": c.Param("id")}) })
	r.GET("/search", func(c *gin.Context) {
		c.JSON(http.StatusOK, gin.H{
			"q":     c.Query("q"),
			"page":  intOr(c.Query("page"), 1),
			"limit": intOr(c.Query("limit"), 10),
		})
	})
	r.POST("/echo", func(c *gin.Context) {
		var body map[string]any
		if err := c.ShouldBindJSON(&body); err != nil {
			c.JSON(http.StatusBadRequest, gin.H{"error": err.Error()})
			return
		}
		c.JSON(http.StatusOK, body)
	})
	g := r.Group("/", requestID, auth)
	g.GET("/middleware", func(c *gin.Context) {
		c.JSON(http.StatusOK, gin.H{"ok": true, "user": c.GetString("user")})
	})

	fmt.Printf("gin listening on %s with GOMAXPROCS=%d\n", port, runtime.GOMAXPROCS(0))
	if err := r.Run("127.0.0.1:" + port); err != nil {
		panic(err)
	}
}
