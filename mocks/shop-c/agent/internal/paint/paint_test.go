package paint

import (
	"bytes"
	"encoding/json"
	"os"
	"path/filepath"
	"regexp"
	"testing"
	"unicode"

	"github.com/a2aproject/a2a-go/v2/a2a"
	"github.com/santhosh-tekuri/jsonschema/v6"
	"golang.org/x/text/unicode/norm"

	"github.com/retz8/a2uiverse-apps/mocks/shop-c/agent/internal/stock"
)

// The A2UI v1.0 schemas in testdata/a2ui/v1_0 are copied unchanged from specification/v1_0/json
// of a2ui-project/a2ui, and the v1 basic catalog from catalogs/basic/v1, at commit
// 7a776e7a476b61215ec68c6511f3b8f1921d6e24. Refresh them by copying again.
const schemaDir = "testdata/a2ui/v1_0"

// The message schemas reach the catalog as catalog.json beside themselves, so the basic catalog
// is held under that address too, where its own relative references reach common_types.json.
const (
	listSchemaID   = "https://a2ui.org/specification/v1_0/json/agent_to_renderer_list.json"
	catalogAlias   = "https://a2ui.org/specification/v1_0/catalog.json"
	rendererID     = "https://a2ui.org/specification/v1_0/renderer_to_agent.json"
	commonTypesID  = "https://a2ui.org/specification/v1_0/common_types.json"
	agentMessageID = "https://a2ui.org/specification/v1_0/agent_to_renderer.json"
)

func schemas(t *testing.T) (list, renderer *jsonschema.Schema) {
	t.Helper()
	c := jsonschema.NewCompiler()
	c.UseRegexpEngine(regexpEngine)
	add := func(file, id string, edit func(map[string]any)) {
		raw, err := os.ReadFile(filepath.Join(schemaDir, file))
		if err != nil {
			t.Fatal(err)
		}
		doc, err := jsonschema.UnmarshalJSON(bytes.NewReader(raw))
		if err != nil {
			t.Fatal(err)
		}
		if edit != nil {
			edit(doc.(map[string]any))
		}
		if err := c.AddResource(id, doc); err != nil {
			t.Fatal(err)
		}
	}
	add("agent_to_renderer_list.json", listSchemaID, nil)
	add("agent_to_renderer.json", agentMessageID, nil)
	add("renderer_to_agent.json", rendererID, nil)
	add("common_types.json", commonTypesID, nil)
	add("catalog.json", catalogAlias, func(doc map[string]any) { doc["$id"] = catalogAlias })
	var err error
	if list, err = c.Compile(listSchemaID); err != nil {
		t.Fatal(err)
	}
	if renderer, err = c.Compile(rendererID); err != nil {
		t.Fatal(err)
	}
	return list, renderer
}

func asJSON(t *testing.T, v any) any {
	t.Helper()
	raw, err := json.Marshal(v)
	if err != nil {
		t.Fatal(err)
	}
	inst, err := jsonschema.UnmarshalJSON(bytes.NewReader(raw))
	if err != nil {
		t.Fatal(err)
	}
	return inst
}

func testStock(t *testing.T) *stock.Stock {
	t.Helper()
	s, err := stock.Load(stock.DefaultPath())
	if err != nil {
		t.Fatal(err)
	}
	return s
}

// answers is every answer Shop C writes, by what it answers.
func answers(t *testing.T) map[string][]Message {
	t.Helper()
	s := testStock(t)
	camera, _ := s.Open("lumen-x100", false)
	tradeCamera, _ := s.Open("lumen-x100", true)
	sorted, _ := s.Sorted("price", true)
	return map[string][]Message{
		"the listing":            Listing(s.Listing(false), false, ""),
		"trade prices":           Listing(s.Listing(true), true, ""),
		"the note on trade":      Listing(s.Listing(false), false, TradeNote),
		"the policy":             Policy(s.Policy()),
		"a camera opened":        Opened(ListSurface, camera, false),
		"a trade camera opened":  Opened(ListSurface, tradeCamera, true),
		"back to the list":       Back(ListSurface, s.Listing(true), true),
		"sorted":                 Reordered(ListSurface, sorted),
		"a press it cannot take": Said(ListSurface, Unhandled),
	}
}

// Every list of messages Shop C writes validates as an agent-to-renderer message list, each tree
// against the basic catalog.
func TestEveryAnswerValidates(t *testing.T) {
	list, _ := schemas(t)
	for name, messages := range answers(t) {
		t.Run(name, func(t *testing.T) {
			part := Part(messages)
			if err := list.Validate(asJSON(t, part.Data())); err != nil {
				t.Fatalf("%v", err)
			}
			for _, m := range messages {
				if m["version"] != Version {
					t.Fatalf("a message is stamped %v, not %s", m["version"], Version)
				}
			}
		})
	}
}

// An answer's part holds the list of its messages as plain JSON, marked in metadata.mimeType
// and nowhere else.
func TestThePartIsMarkedAsUpstreamAsks(t *testing.T) {
	part := Part(Policy("Ships tomorrow."))
	if got := part.Meta()["mimeType"]; got != MIMEType {
		t.Fatalf("metadata.mimeType is %v", got)
	}
	if part.MediaType != "" {
		t.Fatalf("mediaType is %q; the mark rides metadata.mimeType alone", part.MediaType)
	}
	data, ok := part.Data().([]any)
	if !ok || len(data) != 3 {
		t.Fatalf("data is %T of %v, not a list of the three messages", part.Data(), part.Data())
	}
	if _, ok := data[0].(map[string]any); !ok {
		t.Fatalf("a message is %T, not a JSON object", data[0])
	}
}

func press(name string, context map[string]any) map[string]any {
	return map[string]any{
		"version": Version,
		"action": map[string]any{
			"name": name, "surfaceId": ListSurface, "sourceComponentId": "row",
			"timestamp": "2026-11-14T12:00:00Z", "context": context,
		},
	}
}

// A press is read by its content, from one message or from a list, marked or not; the presses
// Shop C's surfaces carry are valid renderer-to-agent messages.
func TestAPressIsReadByContent(t *testing.T) {
	_, renderer := schemas(t)
	one := press(OpenCamera, map[string]any{"cameraId": "lumen-z6", "view": "trade"})
	if err := renderer.Validate(asJSON(t, one)); err != nil {
		t.Fatal(err)
	}
	marked := a2a.NewDataPart(one)
	marked.Metadata = map[string]any{"mimeType": MIMEType}
	forms := map[string]*a2a.Part{
		"one message, marked":    marked,
		"one message, unmarked":  a2a.NewDataPart(one),
		"a list of messages":     a2a.NewDataPart([]any{one}),
		"a list after an update": a2a.NewDataPart([]any{map[string]any{"version": Version}, one}),
	}
	for name, part := range forms {
		t.Run(name, func(t *testing.T) {
			got, ok := ReadPress([]*a2a.Part{a2a.NewTextPart("ignored"), part})
			if !ok || got.Name != OpenCamera || got.SurfaceID != ListSurface || got.Context["cameraId"] != "lumen-z6" {
				t.Fatalf("read %+v, %v", got, ok)
			}
		})
	}
	if _, ok := ReadPress([]*a2a.Part{a2a.NewTextPart("What cameras do you have?")}); ok {
		t.Fatal("a question read as a press")
	}
}

// The schemas as loaded refuse what the basic catalog does not hold, so a pass above means
// something.
func TestTheSchemasRefuseABrokenTree(t *testing.T) {
	list, _ := schemas(t)
	broken := map[string][]Message{
		"a component the catalog lacks": {updateComponents(ListSurface, []map[string]any{{"id": "root", "component": "Carousel"}})},
		"a Text with no text":           {updateComponents(ListSurface, []map[string]any{{"id": "root", "component": "Text"}})},
		"a heading as a variant":        {updateComponents(ListSurface, []map[string]any{text("root", "Halide Supply", "h3")})},
		"a binding written path":        {updateComponents(ListSurface, []map[string]any{text("root", map[string]any{"path": "/policy"}, "")})},
		"another version": {{"version": "v0.9.1", "createSurface": map[string]any{
			"surfaceId": "x", "catalogId": "https://a2ui.org/specification/v0_9/catalogs/basic/catalog.json",
		}}},
	}
	for name, messages := range broken {
		t.Run(name, func(t *testing.T) {
			if err := list.Validate(asJSON(t, Part(messages).Data())); err == nil {
				t.Fatal("validated")
			}
		})
	}
}

// xidStart and xidContinue are UAX #31's XID_Start and XID_Continue: ID_Start and ID_Continue as
// Unicode derives them, kept to the characters whose NFKC form stays an identifier.
func xidStart(r rune) bool {
	if !idStart(r) {
		return false
	}
	form := []rune(norm.NFKC.String(string(r)))
	if !idStart(form[0]) {
		return false
	}
	for _, c := range form[1:] {
		if !idContinue(c) {
			return false
		}
	}
	return true
}

func xidContinue(r rune) bool {
	if !idContinue(r) {
		return false
	}
	for _, c := range norm.NFKC.String(string(r)) {
		if !idContinue(c) {
			return false
		}
	}
	return true
}

func idStart(r rune) bool {
	return unicode.In(r, unicode.L, unicode.Nl, unicode.Other_ID_Start) && !patterned(r)
}

func idContinue(r rune) bool {
	return (idStart(r) || unicode.In(r, unicode.Mn, unicode.Mc, unicode.Nd, unicode.Pc, unicode.Other_ID_Continue)) && !patterned(r)
}

func patterned(r rune) bool {
	return unicode.In(r, unicode.Pattern_Syntax, unicode.Pattern_White_Space)
}

// identifier is the v1.0 protocol's rule for a component id: ^[\p{XID_Start}_][\p{XID_Continue}]*$.
func identifier(id string) bool {
	for i, r := range []rune(id) {
		if i == 0 && r != '_' && !xidStart(r) || i > 0 && !xidContinue(r) {
			return false
		}
	}
	return id != ""
}

// identifierPattern is the identifier rule as the v1.0 schemas write it, in classes Go's regexp
// does not hold; the schemas are compiled with it read by identifier, every other pattern by Go.
const identifierPattern = `^[\p{XID_Start}_][\p{XID_Continue}]*$`

type identifierRegexp struct{}

func (identifierRegexp) MatchString(s string) bool { return identifier(s) }
func (identifierRegexp) String() string            { return identifierPattern }

func regexpEngine(pattern string) (jsonschema.Regexp, error) {
	if pattern == identifierPattern {
		return identifierRegexp{}, nil
	}
	return regexp.Compile(pattern)
}

// The identifier rule as read here gives the protocol's own examples their verdicts.
func TestTheIdentifierRuleReadsTheProtocolsExamples(t *testing.T) {
	for _, id := range []string{"user_card", "userCard", "UserProfileCard", "submit_form", "item_id_1", "_internal_state"} {
		if !identifier(id) {
			t.Errorf("%q is refused", id)
		}
	}
	for _, id := range []string{"user-card", "1st_item", "User Card", "1stItem", "submit-form", "user#name", "calc$val", ""} {
		if identifier(id) {
			t.Errorf("%q is accepted", id)
		}
	}
}

// Every component id of every answer Shop C writes is an identifier, which the v1.0 schemas do not
// check.
func TestEveryComponentIDIsAnIdentifier(t *testing.T) {
	for name, messages := range answers(t) {
		for _, m := range messages {
			update, ok := m["updateComponents"].(map[string]any)
			if !ok {
				continue
			}
			for _, c := range update["components"].([]map[string]any) {
				if id, _ := c["id"].(string); !identifier(id) {
					t.Errorf("%s: the component id %q is not an identifier", name, id)
				}
			}
		}
	}
}
