package bandwidth

// bdfs.go — fail-closed BDFS-backed artifact eviction.
import (
	"context"
	"fmt"
	"log"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"time"

	dwarfspin "gitlab.com/openos-project/git-management_deving/gitlab-enhanced/ipfs/dwarfs-pin"
)

func bdfsAvailable() string {
	p, err := exec.LookPath("bdfs")
	if err != nil {
		return ""
	}
	return p
}

// demoteArtifact creates an archive but deliberately does not remove the source.
// The caller owns the final deletion decision after archive verification/pinning.
func demoteArtifact(bdfs, artifactPath, archiveDir string) (string, error) {
	if err := os.MkdirAll(archiveDir, 0755); err != nil {
		return "", fmt.Errorf("bdfs: create archive dir %s: %w", archiveDir, err)
	}

	base := filepath.Base(artifactPath)
	stem := strings.TrimSuffix(base, filepath.Ext(base))
	archiveName := fmt.Sprintf("%s-%s.dwarfs", stem, time.Now().UTC().Format("20060102T150405.000000000Z"))
	archivePath := filepath.Join(archiveDir, archiveName)

	cmd := exec.Command(bdfs, "demote", "--blend-path", artifactPath,
		"--image-name", archivePath, "--compression", "zstd")
	out, err := cmd.CombinedOutput()
	if err != nil {
		return "", fmt.Errorf("bdfs demote %s: %w\n%s", artifactPath, err, strings.TrimSpace(string(out)))
	}

	// Exit status alone is insufficient: require a regular, non-empty archive
	// and flush both the file and its directory entry before source deletion.
	info, err := os.Lstat(archivePath)
	if err != nil {
		return "", fmt.Errorf("bdfs archive missing after demote: %w", err)
	}
	if !info.Mode().IsRegular() || info.Size() == 0 {
		return "", fmt.Errorf("bdfs archive is not a non-empty regular file: %s", archivePath)
	}

	f, err := os.OpenFile(archivePath, os.O_RDONLY, 0)
	if err != nil {
		return "", fmt.Errorf("open archive for verification: %w", err)
	}
	syncErr := f.Sync()
	closeErr := f.Close()
	if syncErr != nil {
		return "", fmt.Errorf("sync archive: %w", syncErr)
	}
	if closeErr != nil {
		return "", fmt.Errorf("close archive: %w", closeErr)
	}

	dir, err := os.Open(archiveDir)
	if err != nil {
		return "", fmt.Errorf("open archive directory: %w", err)
	}
	dirSyncErr := dir.Sync()
	dirCloseErr := dir.Close()
	if dirSyncErr != nil {
		return "", fmt.Errorf("sync archive directory: %w", dirSyncErr)
	}
	if dirCloseErr != nil {
		return "", fmt.Errorf("close archive directory: %w", dirCloseErr)
	}

	return archivePath, nil
}

// evictArtifactFile removes an artifact only when the selected policy has
// completed. With archiveDir configured, missing BDFS, failed demotion,
// invalid archive, or failed configured IPFS pin retains the source for retry.
// With archiveDir empty, direct deletion is the explicit non-archival policy.
func evictArtifactFile(artifactPath, archiveDir string, pinners ...*dwarfspin.Pinner) bool {
	if archiveDir == "" {
		if err := os.Remove(artifactPath); err != nil && !os.IsNotExist(err) {
			log.Printf("[bandwidth] remove artifact %s: %v", artifactPath, err)
			return false
		}
		return true
	}

	bdfs := bdfsAvailable()
	if bdfs == "" {
		log.Printf("[bandwidth] bdfs unavailable; retaining artifact %s", artifactPath)
		return false
	}

	archive, err := demoteArtifact(bdfs, artifactPath, archiveDir)
	if err != nil {
		log.Printf("[bandwidth] bdfs archive failed; retaining artifact %s: %v", artifactPath, err)
		return false
	}

	var pinner *dwarfspin.Pinner
	if len(pinners) > 0 {
		pinner = pinners[0]
	}
	if pinner != nil {
		ctx, cancel := context.WithTimeout(context.Background(), 10*time.Minute)
		result, pinErr := pinner.Pin(ctx, archive)
		cancel()
		if pinErr != nil {
			log.Printf("[bandwidth] ipfs pin failed; retaining original %s: %v", artifactPath, pinErr)
			return false
		}
		if !result.Cached {
			log.Printf("[bandwidth] ipfs pinned %s → %s", archive, result.CID)
		}
	}

	if err := os.Remove(artifactPath); err != nil && !os.IsNotExist(err) {
		log.Printf("[bandwidth] archive %s verified but original %s could not be removed: %v", archive, artifactPath, err)
		return false
	}
	log.Printf("[bandwidth] archived artifact %s → %s", artifactPath, archive)
	return true
}
