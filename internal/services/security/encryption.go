package security

import (
	"crypto/aes"
	"crypto/cipher"
	"crypto/rand"
	"encoding/base64"
	"io"
)

func Encrypt(textToEncrypt string, key []byte) (string, error) {
	block, err := aes.NewCipher(key)
	if err != nil {
		return "", err
	}

	gcm, err := cipher.NewGCM(block)
	if err != nil {
		return "", err
	}

	nonce := make([]byte, gcm.NonceSize())
	if _, err := io.ReadFull(rand.Reader, nonce); err != nil {
		return "", err
	}

	cipherText := gcm.Seal(nonce, nonce, []byte(textToEncrypt), nil)

	return base64.StdEncoding.EncodeToString(cipherText), nil
}

func Decrypt(textToDecrypt string, key []byte) (string, error) {
	data, _ := base64.StdEncoding.DecodeString(textToDecrypt)
	block, _ := aes.NewCipher(key)
	gcm, _ := cipher.NewGCM(block)

	nonceSize := gcm.NonceSize()
	nonce, ciphertext := data[:nonceSize], data[nonceSize:]

	plainText, err := gcm.Open(nil, nonce, ciphertext, nil)
	return string(plainText), err
}
