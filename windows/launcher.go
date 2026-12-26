//go:build windows

// Locate the packaged interpreter without relying on PATH or shell quoting.
package main

import (
	"bufio"
	"fmt"
	"os"
	"os/exec"
	"path/filepath"
)

func start() error {
	exe, err := os.Executable()
	if err != nil {
		return err
	}
	dir := filepath.Dir(exe)
	args := []string{"-I", "-B", "-X", "utf8", filepath.Join(dir, "app", "main.py"), "--desktop"}
	if len(os.Args) == 2 && os.Args[1] == "--no-browser" {
		args = append(args, "--no-browser")
	}
	cmd := exec.Command(filepath.Join(dir, "runtime", "python.exe"), args...)
	cmd.Dir = dir
	cmd.Stdin, cmd.Stdout, cmd.Stderr = os.Stdin, os.Stdout, os.Stderr
	return cmd.Run()
}
func main() {
	if err := start(); err != nil {
		fmt.Fprintln(os.Stderr, "JournalPilot could not start. Extract the entire ZIP first. 请完整解压后再启动。", err)
		if len(os.Args) == 1 {
			fmt.Println("Press Enter to close · 按回车关闭")
			bufio.NewReader(os.Stdin).ReadString('\n')
		}
		os.Exit(1)
	}
}
