package initSSH

import (
	"io"

	"github.com/byt3roof/odoo-backup/internal/config"
	"golang.org/x/crypto/ssh"
)

func createSSHClient(cfg *config.Config) (*ssh.Client, error) {
	sshConfig := &ssh.ClientConfig{
		User: cfg.SSHUser,
		Auth: []ssh.AuthMethod{
			ssh.Password(cfg.SSHPassword),
		},
		HostKeyCallback: ssh.InsecureIgnoreHostKey(),
	}

	return ssh.Dial("tcp", cfg.RemoteAddr, sshConfig)
}

func ConnectToServer(cfg *config.Config, command string) (string, error) {
	client, err := createSSHClient(cfg)
	if err != nil {
		return "", err
	}
	defer client.Close()

	session, err := client.NewSession()
	if err != nil {
		return "", err
	}
	defer client.Close()

	output, err := session.CombinedOutput(command)
	return string(output), err
}

func StreamRemoteOutput(cfg *config.Config, command string, dst io.Writer) error {
	client, err := createSSHClient(cfg)
	if err != nil {
		return err
	}
	defer client.Close()

	session, err := client.NewSession()
	if err != nil {
		return err
	}
	defer session.Close()

	session.Stdout = dst

	return session.Run(command)
}
