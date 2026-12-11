module github.com/Interested-Deving-1896/btrfs-dwarfs-framework/bandwidth

go 1.25.0

require (
	gitlab.com/openos-project/git-management_deving/gitlab-enhanced v0.0.0
	gitlab.com/openos-project/git-management_deving/gitlab-enhanced/ipfs/dwarfs-pin v0.0.0
)

replace gitlab.com/openos-project/git-management_deving/gitlab-enhanced => ../integrations/gitlab-enhanced
replace gitlab.com/openos-project/git-management_deving/gitlab-enhanced/ipfs/dwarfs-pin => ../integrations/gitlab-enhanced/ipfs/dwarfs-pin
