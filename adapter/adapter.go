package main

// The adapter, built to his design (2026-12-17):
//
//   - Caddy hands every /ht+... path to this one program, untouched.
//   - The path is the input array's typology: four segments in
//     order — ht, he, bo, fo — each one base62 text.
//   - unBase62 converts each segment to its object. That is all
//     the converter does.
//   - loopFix walks each object's values and resolves {{slot}}
//     references between the object's own fields.
//   - The page is a multidimensional array: rows of values.
//     loopAssemble walks the rows, then the values in each row,
//     and writes the page. It knows nothing about what the
//     values are for — only the typology has to match.
//   - The same two loops serve any assembly of this shape,
//     page or game: only the rows change.

import (
	"bytes"
	"crypto/rand"
	"encoding/hex"
	"encoding/json"
	"fmt"
	"math/big"
	"net/http"
	"os"
	"strings"
	"sync"
	"time"
)

const alphabet = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"

// base62 turns text into a base62 string: the bytes are one big
// number written in base 62; each leading zero byte is one '0'.
func base62(text string) string {
	data := []byte(text)
	zeros := 0
	for zeros < len(data) && data[zeros] == 0 {
		zeros++
	}
	number := new(big.Int).SetBytes(data)
	base := big.NewInt(62)
	remainder := new(big.Int)
	var out []byte
	for number.Sign() > 0 {
		number.DivMod(number, base, remainder)
		out = append([]byte{alphabet[remainder.Int64()]}, out...)
	}
	return strings.Repeat("0", zeros) + string(out)
}

// unBase62 turns a base62 string back into the text it was made from.
func unBase62(segment string) string {
	number := new(big.Int)
	base := big.NewInt(62)
	for _, char := range segment {
		digit := strings.IndexRune(alphabet, char)
		if digit < 0 {
			return ""
		}
		number.Mul(number, base)
		number.Add(number, big.NewInt(int64(digit)))
	}
	zeros := 0
	for zeros < len(segment) && segment[zeros] == '0' {
		zeros++
	}
	return string(append(make([]byte, zeros), number.Bytes()...))
}

// convertAll decodes every segment in parallel and waits for all
// of them — WaitGroup.Wait is the await. Each goroutine writes
// only its own index of the results, so there is no race.
func convertAll(segments []string) []string {
	texts := make([]string, len(segments))
	var wait sync.WaitGroup
	for i, segment := range segments {
		wait.Add(1)
		go func(i int, segment string) {
			defer wait.Done()
			texts[i] = unBase62(segment)
		}(i, segment)
	}
	wait.Wait()
	return texts
}

// field is one name/value pair of an object, in order.
type field struct {
	Name  string
	Value string
}

// objectFields reads a JSON object's fields in the order they
// appear. A string value is taken as itself; any other value is
// written as its compact JSON text.
func objectFields(text string) []field {
	dec := json.NewDecoder(bytes.NewReader([]byte(text)))
	open, err := dec.Token()
	if err != nil || open != json.Delim('{') {
		return nil
	}
	var fields []field
	for dec.More() {
		key, err := dec.Token()
		if err != nil {
			return fields
		}
		var raw json.RawMessage
		if err := dec.Decode(&raw); err != nil {
			return fields
		}
		value := string(raw)
		var plain string
		if err := json.Unmarshal(raw, &plain); err == nil {
			value = plain
		}
		fields = append(fields, field{Name: key.(string), Value: value})
	}
	return fields
}

// piece is one part of a value: literal text, or a slot name
// that was inside {{ }}.
type piece struct {
	Text string
	Slot string
}

// splitBraces cuts a value at {{ and }} into literal and slot pieces.
func splitBraces(text string) []piece {
	var pieces []piece
	rest := text
	for {
		open := strings.Index(rest, "{{")
		if open < 0 {
			if rest != "" {
				pieces = append(pieces, piece{Text: rest})
			}
			break
		}
		if open > 0 {
			pieces = append(pieces, piece{Text: rest[:open]})
		}
		rest = rest[open+2:]
		end := strings.Index(rest, "}}")
		if end < 0 {
			pieces = append(pieces, piece{Slot: rest})
			break
		}
		pieces = append(pieces, piece{Slot: rest[:end]})
		rest = rest[end+2:]
	}
	return pieces
}

// loopFix walks one object's values and resolves every {{slot}}
// from the object's own fields: a slot writes the value of the
// field it names. It returns the fixed values, in order.
func loopFix(fields []field) []string {
	byName := make(map[string]string, len(fields))
	for _, f := range fields {
		byName[f.Name] = f.Value
	}
	values := make([]string, len(fields))
	for i, f := range fields {
		var fixed strings.Builder
		for _, p := range splitBraces(f.Value) {
			if p.Slot != "" {
				fixed.WriteString(byName[p.Slot])
			} else {
				fixed.WriteString(p.Text)
			}
		}
		values[i] = fixed.String()
	}
	return values
}

// loopAssemble walks the page array row by row, value by value,
// and writes the page. One loop shape, any assembly.
func loopAssemble(rows [][]string) string {
	var page strings.Builder
	for _, row := range rows {
		for _, value := range row {
			page.WriteString(value)
		}
	}
	return page.String()
}

// pageRows lays the four parts into the page array. The ht
// values join into the {{attr}} slot of the opening tag, as in
// his schema; the fixed rows are data, like every other row.
func pageRows(parts [][]string) [][]string {
	return [][]string{
		{"<!doctype html><html ", strings.Join(parts[0], " "), "><head>"},
		{"[pq.head]"},
		parts[1], // he values
		{"</head><body>"},
		{"[pq.engine]"},
		parts[2], // bo values
		{"[pq.footer]"},
		parts[3], // fo values
		{"</body></html>"},
	}
}

// buildPage runs the whole pipeline for one request: convert,
// fix each object, lay out the rows, assemble.
func buildPage(segments []string) string {
	texts := convertAll(segments)
	parts := make([][]string, 4)
	for i, text := range texts {
		parts[i] = loopFix(objectFields(text))
	}
	return loopAssemble(pageRows(parts))
}

// pathSegments splits a page path into its four segments, in
// typology order. It reports false for any other path shape.
func pathSegments(path string) ([]string, bool) {
	path = strings.ReplaceAll(path, "_", "+")
	parts := strings.Split(strings.Trim(path, "/"), "/")
	if len(parts) != 5 || parts[4] != "base.html" {
		return nil, false
	}
	prefixes := []string{"ht+", "he+", "bo+", "fo+"}
	segments := make([]string, 4)
	for i, prefix := range prefixes {
		if !strings.HasPrefix(parts[i], prefix) {
			return nil, false
		}
		segments[i] = strings.TrimPrefix(parts[i], prefix)
	}
	return segments, true
}

// blobMode reports whether the ht object carries the blob-feed
// attribute: any field whose value contains data-qos="blob". The
// attribute is ordinary ht text — in page mode it writes into the
// opening tag as a marker; in blob mode it switches the reply.
func blobMode(htText string) bool {
	for _, f := range objectFields(htText) {
		if strings.Contains(f.Value, "data-qos=\"blob\"") {
			return true
		}
	}
	return false
}

// feed is the blob-mode reply body: the four segment texts, as
// they arrived, under their typology names.
type feed struct {
	Ht string `json:"ht"`
	He string `json:"he"`
	Bo string `json:"bo"`
	Fo string `json:"fo"`
}

// serveFeed answers a blob-mode request: the segments themselves
// in a JSON envelope, undecoded — converting stays the caller's
// side, in the userscript.
func serveFeed(w http.ResponseWriter, segments []string) {
	body, err := json.Marshal(feed{segments[0], segments[1], segments[2], segments[3]})
	if err != nil {
		http.Error(w, err.Error(), http.StatusInternalServerError)
		return
	}
	w.Header().Set("Content-Type", "application/json")
	w.Write(body)
}

// ---------- session cookie + subdomain beacon (2026-12-25) ----------

// sessionCookie is the one cookie the adapter issues: a random
// session id, scoped to the whole quantos.one domain so the
// browser sends it automatically with requests to any subdomain.
const sessionCookie = "qos"

// ensureSession returns the request's session id, issuing one
// (Set-Cookie, Domain=quantos.one) when the request carries none.
func ensureSession(w http.ResponseWriter, r *http.Request) string {
	if c, err := r.Cookie(sessionCookie); err == nil && c.Value != "" {
		return c.Value
	}
	raw := make([]byte, 16)
	if _, err := rand.Read(raw); err != nil {
		return ""
	}
	sid := hex.EncodeToString(raw)
	http.SetCookie(w, &http.Cookie{
		Name:     sessionCookie,
		Value:    sid,
		Domain:   "quantos.one",
		Path:     "/",
		MaxAge:   30 * 24 * 3600,
		Secure:   true,
		HttpOnly: true,
		SameSite: http.SameSiteLaxMode,
	})
	return sid
}

// hostLabel returns the single subdomain label of a
// <label>.quantos.one host, or false for the apex and other hosts.
func hostLabel(host string) (string, bool) {
	if i := strings.Index(host, ":"); i >= 0 {
		host = host[:i]
	}
	const suffix = ".quantos.one"
	if !strings.HasSuffix(host, suffix) {
		return "", false
	}
	label := strings.TrimSuffix(host, suffix)
	if label == "" || strings.Contains(label, ".") {
		return "", false
	}
	return label, true
}

// validLabel reports whether a label stays inside the beacon
// alphabet: bijective base-26 letters plus '0' as the 27th symbol.
func validLabel(label string) bool {
	if len(label) == 0 || len(label) > 63 {
		return false
	}
	for _, c := range label {
		if (c < 'a' || c > 'z') && c != '0' {
			return false
		}
	}
	return true
}

// serveBeacon answers a subdomain request: it binds the label to
// the session id the browser sent with it, appends one JSON line
// to the beacon log, and replies 204.
func serveBeacon(w http.ResponseWriter, r *http.Request, label, sid string) {
	line, _ := json.Marshal(map[string]string{
		"t":     time.Now().UTC().Format(time.RFC3339),
		"label": label,
		"sid":   sid,
		"path":  r.URL.Path,
	})
	path := os.Getenv("QOS_BEACON_LOG")
	if path == "" {
		path = "beacon.log"
	}
	if f, err := os.OpenFile(path, os.O_APPEND|os.O_CREATE|os.O_WRONLY, 0644); err == nil {
		f.Write(append(line, '\n'))
		f.Close()
	}
	w.WriteHeader(http.StatusNoContent)
}

// serveAsk answers Caddy's on-demand TLS ask: 200 only for a
// single valid label under quantos.one, 403 for anything else.
func serveAsk(w http.ResponseWriter, r *http.Request) {
	domain := r.URL.Query().Get("domain")
	if label, ok := hostLabel(domain); ok && validLabel(label) {
		w.WriteHeader(http.StatusOK)
		return
	}
	w.WriteHeader(http.StatusForbidden)
}

// serveHTTP answers one request: /health, or a page path whose
// assembled page is the reply. Anything else is a 404.
func serveHTTP(w http.ResponseWriter, r *http.Request) {
	if r.URL.Path == "/health" {
		fmt.Fprint(w, "ok")
		return
	}
	if r.URL.Path == "/ask" {
		serveAsk(w, r)
		return
	}
	if label, ok := hostLabel(r.Host); ok {
		sid := ""
		if c, err := r.Cookie(sessionCookie); err == nil {
			sid = c.Value
		}
		serveBeacon(w, r, label, sid)
		return
	}
	ensureSession(w, r)
	segments, ok := pathSegments(r.URL.Path)
	if !ok {
		http.NotFound(w, r)
		return
	}
	if blobMode(unBase62(segments[0])) {
		serveFeed(w, segments)
		return
	}
	w.Header().Set("Content-Type", "text/html; charset=utf-8")
	fmt.Fprint(w, buildPage(segments))
}

// main serves on QOS_ADDR (default 127.0.0.1:8794), the port
// Caddy proxies /ht+* to. With the argument "demo" it runs his
// example page through the pipeline and prints it instead.
func main() {
	if len(os.Args) > 1 && os.Args[1] == "demo" {
		segments := []string{
			base62(`{"attr":"lang=\"en\""}`),
			base62(`{"title":"<title>QuantOS</title>"}`),
			base62(`{"main":"<p>Hello</p>"}`),
			base62(`{}`),
		}
		fmt.Println(buildPage(segments))
		return
	}
	addr := os.Getenv("QOS_ADDR")
	if addr == "" {
		addr = "127.0.0.1:8794"
	}
	http.HandleFunc("/", serveHTTP)
	if err := http.ListenAndServe(addr, nil); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}
