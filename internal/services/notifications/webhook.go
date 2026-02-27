package notifications

import (
	"bytes"
	"encoding/json"
	"fmt"
	"net/http"
)

type Embed struct {
	Title       string                 `json:"title"`
	Description string                 `json:"description"`
	Color       int                    `json:"color"`
	Timestamp   string                 `json:"timestamp"`
	Footer      map[string]interface{} `json:"footer"`
}

type DiscordPayload struct {
	Embeds []Embed `json:"embeds"`
}

func SendDiscordWebhook(url string, payload DiscordPayload) error {
	jsonData, err := json.Marshal(payload)
	if err != nil {
		return err
	}

	resp, err := http.Post(url, "application/json", bytes.NewBuffer(jsonData))
	if err != nil {
		return err
	}
	defer resp.Body.Close()

	if resp.StatusCode < 200 || resp.StatusCode >= 300 {
		return fmt.Errorf("webhook failed with status code: %d", resp.StatusCode)
	}

	return nil
}
