package notifications

import (
	"fmt"
	"os"
	"testing"
	"time"
)

func TestSendDiscordWebhook(t *testing.T) {
	uri := os.Getenv("DISCORD_WEBHOOK")
	if uri == "" {
		t.Skip("DISCORD_WEBHOOK is not set")
	}

	payload := DiscordPayload{
		Embeds: []Embed{
			{
				Title:       "test",
				Description: "This is a failure test",
				Timestamp:   time.Now().Format(time.RFC3339),
				Footer: map[string]interface{}{
					"text": "Go",
				},
			},
		},
	}

	noti := SendToDiscord(uri, payload, false)
	fmt.Println(noti)
}
