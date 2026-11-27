package bandwidth

import (
	"os"
	"path/filepath"
	"testing"
	"time"
)

func TestEvictArtifactFile_NoArchivePolicyDeletes(t *testing.T) {
	f := filepath.Join(t.TempDir(), "artifact.zip")
	if err := os.WriteFile(f, []byte("payload"), 0644); err != nil { t.Fatal(err) }
	if !evictArtifactFile(f, "") { t.Fatal("expected explicit non-archive deletion to succeed") }
	if _, err := os.Stat(f); !os.IsNotExist(err) { t.Fatal("expected artifact removed") }
}

func TestEvictArtifactFile_BdfsAbsentRetainsSource(t *testing.T) {
	dir := t.TempDir()
	f := filepath.Join(dir, "artifact.zip")
	if err := os.WriteFile(f, []byte("payload"), 0644); err != nil { t.Fatal(err) }
	t.Setenv("PATH", t.TempDir())
	if evictArtifactFile(f, filepath.Join(dir, "archives")) { t.Fatal("expected retry when bdfs is absent") }
	if _, err := os.Stat(f); err != nil { t.Fatalf("source must be retained: %v", err) }
}

func TestEvictArtifactFile_BdfsFailureRetainsSource(t *testing.T) {
	dir := t.TempDir()
	f := filepath.Join(dir, "artifact.zip")
	if err := os.WriteFile(f, []byte("payload"), 0644); err != nil { t.Fatal(err) }
	bin := t.TempDir()
	script := filepath.Join(bin, "bdfs")
	if err := os.WriteFile(script, []byte("#!/bin/sh\nexit 1\n"), 0755); err != nil { t.Fatal(err) }
	t.Setenv("PATH", bin)
	if evictArtifactFile(f, filepath.Join(dir, "archives")) { t.Fatal("expected retry when demote fails") }
	if _, err := os.Stat(f); err != nil { t.Fatalf("source must be retained: %v", err) }
}

func TestEvictArtifactFile_BdfsSuccessArchivesThenRemoves(t *testing.T) {
	dir := t.TempDir()
	f := filepath.Join(dir, "artifact.zip")
	if err := os.WriteFile(f, []byte("payload"), 0644); err != nil { t.Fatal(err) }
	archiveDir := filepath.Join(dir, "archives")
	bin := t.TempDir()
	script := filepath.Join(bin, "bdfs")
	body := "#!/bin/sh\nwhile [ $# -gt 0 ]; do case \"$1\" in --image-name) shift; IMAGE=\"$1\";; esac; shift; done\n/bin/mkdir -p \"$(/usr/bin/dirname \"$IMAGE\")\"\nprintf archive > \"$IMAGE\"\n"
	if err := os.WriteFile(script, []byte(body), 0755); err != nil { t.Fatal(err) }
	t.Setenv("PATH", bin)
	if !evictArtifactFile(f, archiveDir) { t.Fatal("expected successful archive eviction") }
	if _, err := os.Stat(f); !os.IsNotExist(err) { t.Fatal("expected source removed after verified archive") }
	entries, err := os.ReadDir(archiveDir)
	if err != nil || len(entries) != 1 { t.Fatalf("expected one archive, entries=%v err=%v", entries, err) }
}

func TestEvictArtifactFile_ZeroLengthArchiveRetainsSource(t *testing.T) {
	dir := t.TempDir()
	f := filepath.Join(dir, "artifact.zip")
	if err := os.WriteFile(f, []byte("payload"), 0644); err != nil { t.Fatal(err) }
	archiveDir := filepath.Join(dir, "archives")
	bin := t.TempDir()
	script := filepath.Join(bin, "bdfs")
	body := "#!/bin/sh\nwhile [ $# -gt 0 ]; do case \"$1\" in --image-name) shift; IMAGE=\"$1\";; esac; shift; done\n/bin/mkdir -p \"$(/usr/bin/dirname \"$IMAGE\")\"\n: > \"$IMAGE\"\n"
	if err := os.WriteFile(script, []byte(body), 0755); err != nil { t.Fatal(err) }
	t.Setenv("PATH", bin)
	if evictArtifactFile(f, archiveDir) { t.Fatal("zero-length archive must not permit deletion") }
	if _, err := os.Stat(f); err != nil { t.Fatalf("source must be retained: %v", err) }
}

func TestEvictExpiredArtifactsKeepsRecordWhenArchiveUnavailable(t *testing.T) {
	dir := t.TempDir()
	artifact := filepath.Join(dir, "old.zip")
	if err := os.WriteFile(artifact, []byte("payload"), 0644); err != nil { t.Fatal(err) }
	db := filepath.Join(dir, "bandwidth.db")
	svc, err := New(Config{Enabled:true, DBPath:db, ArtifactRetentionDays:1, BdfsArchiveDir:filepath.Join(dir,"archives")})
	if err != nil { t.Fatal(err) }
	defer svc.db.Close()
	if err := svc.RegisterArtifact(ArtifactRecord{Path:artifact, SizeBytes:7, CreatedAt:time.Now().AddDate(0,0,-5)}); err != nil { t.Fatal(err) }
	t.Setenv("PATH", t.TempDir())
	svc.evictArtifacts()
	var count int
	if err := svc.db.QueryRow("SELECT COUNT(*) FROM artifacts").Scan(&count); err != nil { t.Fatal(err) }
	if count != 1 { t.Fatalf("expected record retained for retry, got %d", count) }
	if _, err := os.Stat(artifact); err != nil { t.Fatalf("expected source retained: %v", err) }
}
