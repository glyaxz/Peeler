package main

import (
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"os"

	"github.com/hpidcock/ap/internal/paths"
	"github.com/hpidcock/ap/internal/securestore"
	"github.com/hpidcock/ap/internal/vault"
)

func export(output io.Writer) error {
	data, err := securestore.ReadFile(paths.VaultFile())
	if errors.Is(err, os.ErrNotExist) {
		return errors.New("AP vault is not initialized")
	}
	if errors.Is(err, securestore.ErrCannotDecrypt) {
		return errors.New("AP vault cannot be decrypted with the configured master key")
	}
	if err != nil {
		return errors.New("could not read AP vault")
	}

	var stored struct {
		Credentials []vault.Credential `json:"credentials"`
	}
	if err := json.Unmarshal(data, &stored); err != nil {
		return errors.New("AP vault contains invalid data")
	}
	if stored.Credentials == nil {
		stored.Credentials = []vault.Credential{}
	}
	if err := json.NewEncoder(output).Encode(stored.Credentials); err != nil {
		return fmt.Errorf("could not encode AP vault: %w", err)
	}
	return nil
}

func main() {
	if err := export(os.Stdout); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}
