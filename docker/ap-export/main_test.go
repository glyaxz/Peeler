package main

import (
	"bytes"
	"encoding/json"
	"os"
	"path/filepath"
	"testing"

	"github.com/hpidcock/ap/internal/paths"
	"github.com/hpidcock/ap/internal/securestore"
)

func TestExportReadsVaultAndFailsClosed(t *testing.T) {
	configHome := t.TempDir()
	t.Setenv("XDG_CONFIG_HOME", configHome)
	t.Setenv("AP_NO_KEYRING", "1")

	var output bytes.Buffer
	if err := export(&output); err == nil || err.Error() != "AP vault is not initialized" {
		t.Fatalf("expected missing-vault error, got %v", err)
	}

	if err := os.MkdirAll(filepath.Dir(paths.VaultFile()), 0o700); err != nil {
		t.Fatal(err)
	}
	stored := []byte(`{"credentials":[{"domain":"example.com","username":"fixture"}]}`)
	if err := securestore.WriteFile(paths.VaultFile(), stored); err != nil {
		t.Fatal(err)
	}
	if err := export(&output); err != nil {
		t.Fatalf("export valid vault: %v", err)
	}

	var decoded []map[string]any
	if err := json.Unmarshal(output.Bytes(), &decoded); err != nil {
		t.Fatalf("decode exported vault: %v", err)
	}
	if len(decoded) != 1 || decoded[0]["domain"] != "example.com" {
		t.Fatalf("unexpected exported vault: %#v", decoded)
	}

	if err := os.WriteFile(paths.VaultFile(), []byte("not an encrypted vault"), 0o600); err != nil {
		t.Fatal(err)
	}
	output.Reset()
	if err := export(&output); err == nil ||
		err.Error() != "AP vault cannot be decrypted with the configured master key" {
		t.Fatalf("expected undecryptable-vault error, got %v", err)
	}
	if output.Len() != 0 {
		t.Fatal("exporter wrote output for an undecryptable vault")
	}
}
