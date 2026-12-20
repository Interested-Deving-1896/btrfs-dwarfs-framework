//! Shared Rust validation core for the Meta Mirror BDFS Blended Namespace.
//! This dependency-free core performs no I/O, network access, or provider writes.

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct PackageDescriptor {
    pub schema_version: u32,
    pub format: String,
    pub package_id: String,
    pub repository_id: String,
    pub source_revision: String,
    pub assembly_sha256: String,
    pub rust_artifact_sha256: String,
    pub full_pipeline_run_id: String,
    pub mirror_run_id: String,
    pub eligible: bool,
    pub trusted: bool,
    pub all_mirrors_verified: bool,
    pub full_pipeline_verified: bool,
    pub rust_build_verified: bool,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct MetapackageDescriptor {
    pub schema_version: u32,
    pub format: String,
    pub metapackage_id: String,
    pub collection_id: String,
    pub display_name: String,
    pub component_package_ids: Vec<String>,
    pub component_set_sha256: String,
    pub all_components_verified: bool,
    pub published: bool,
    pub namespace_mutated: bool,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub enum ValidationError {
    UnsupportedSchema, WrongFormat, InvalidPackageId, MissingRepositoryIdentity,
    InvalidSourceRevision, InvalidAssemblyDigest, InvalidRustArtifactDigest,
    MissingPipelineRun, MissingMirrorRun, NotEligible, UntrustedEvidence,
    MirrorsIncomplete, FullPipelineUnverified, RustBuildUnverified,
    InvalidMetapackageId, InvalidCollectionId, MissingDisplayName,
    MissingComponents, DuplicateComponent, InvalidComponentSetDigest,
    ComponentInventoryMismatch, ComponentNotEligible, ComponentsNotVerified,
    PublicationForbidden, NamespaceMutationForbidden,
}

fn is_hex(value: &str, len: usize) -> bool {
    value.len() == len && value.bytes().all(|b| b.is_ascii_hexdigit())
}

pub fn validate_package(p: &PackageDescriptor) -> Result<(), ValidationError> {
    if p.schema_version != 1 { return Err(ValidationError::UnsupportedSchema); }
    if p.format != "bdfs-meta-mirror-package-v1" { return Err(ValidationError::WrongFormat); }
    if !is_hex(&p.package_id, 64) { return Err(ValidationError::InvalidPackageId); }
    if p.repository_id.trim().is_empty() { return Err(ValidationError::MissingRepositoryIdentity); }
    if !is_hex(&p.source_revision, 40) { return Err(ValidationError::InvalidSourceRevision); }
    if !is_hex(&p.assembly_sha256, 64) { return Err(ValidationError::InvalidAssemblyDigest); }
    if !is_hex(&p.rust_artifact_sha256, 64) { return Err(ValidationError::InvalidRustArtifactDigest); }
    if p.full_pipeline_run_id.trim().is_empty() { return Err(ValidationError::MissingPipelineRun); }
    if p.mirror_run_id.trim().is_empty() { return Err(ValidationError::MissingMirrorRun); }
    if !p.eligible { return Err(ValidationError::NotEligible); }
    if !p.trusted { return Err(ValidationError::UntrustedEvidence); }
    if !p.all_mirrors_verified { return Err(ValidationError::MirrorsIncomplete); }
    if !p.full_pipeline_verified { return Err(ValidationError::FullPipelineUnverified); }
    if !p.rust_build_verified { return Err(ValidationError::RustBuildUnverified); }
    Ok(())
}

/// Validates an explicit metapackage against its complete component inventory.
/// Each component is independently revalidated; collection membership cannot
/// promote an ineligible or untrusted repository package.
pub fn validate_metapackage(
    meta: &MetapackageDescriptor,
    components: &[PackageDescriptor],
) -> Result<(), ValidationError> {
    if meta.schema_version != 1 { return Err(ValidationError::UnsupportedSchema); }
    if meta.format != "bdfs-meta-mirror-metapackage-v1" { return Err(ValidationError::WrongFormat); }
    if !is_hex(&meta.metapackage_id, 64) { return Err(ValidationError::InvalidMetapackageId); }
    if meta.collection_id.trim().is_empty()
        || !meta.collection_id.bytes().all(|b| b.is_ascii_lowercase() || b.is_ascii_digit() || b == b'.' || b == b'-') {
        return Err(ValidationError::InvalidCollectionId);
    }
    if meta.display_name.trim().is_empty() { return Err(ValidationError::MissingDisplayName); }
    if meta.component_package_ids.is_empty() { return Err(ValidationError::MissingComponents); }
    if !is_hex(&meta.component_set_sha256, 64) { return Err(ValidationError::InvalidComponentSetDigest); }
    let mut seen = std::collections::BTreeSet::new();
    for id in &meta.component_package_ids {
        if !is_hex(id, 64) { return Err(ValidationError::InvalidPackageId); }
        if !seen.insert(id) { return Err(ValidationError::DuplicateComponent); }
    }
    if components.len() != meta.component_package_ids.len() {
        return Err(ValidationError::ComponentInventoryMismatch);
    }
    let mut verified_component_ids = std::collections::BTreeSet::new();
    for component in components {
        if !verified_component_ids.insert(component.package_id.clone()) {
            return Err(ValidationError::DuplicateComponent);
        }
        if !meta.component_package_ids.contains(&component.package_id) {
            return Err(ValidationError::ComponentInventoryMismatch);
        }
        validate_package(component).map_err(|_| ValidationError::ComponentNotEligible)?;
    }
    if verified_component_ids.len() != seen.len() {
        return Err(ValidationError::ComponentInventoryMismatch);
    }
    if !meta.all_components_verified { return Err(ValidationError::ComponentsNotVerified); }
    if meta.published { return Err(ValidationError::PublicationForbidden); }
    if meta.namespace_mutated { return Err(ValidationError::NamespaceMutationForbidden); }
    Ok(())
}

/// Storage adapters must preserve immutability and must not treat validation
/// success as write authorization.
pub trait NamespaceBackend {
    type Error;
    fn lookup(&self, package_id: &str) -> Result<Option<PackageDescriptor>, Self::Error>;
}

/// Read-only client contract shared by CLI, desktop, and KDE integrations.
pub trait NamespaceClient {
    type Error;
    fn get_package(&self, package_id: &str) -> Result<Option<PackageDescriptor>, Self::Error>;
}

/// Server-side intake contract. Implementations must revalidate before future
/// storage writes and obtain explicit authorization separately.
pub trait NamespaceServer {
    type Error;
    fn inspect_candidate(&self, candidate: &PackageDescriptor) -> Result<(), Self::Error>;
}

#[cfg(test)]
mod tests {
    use super::*;
    fn valid() -> PackageDescriptor {
        PackageDescriptor {
            schema_version: 1, format: "bdfs-meta-mirror-package-v1".into(),
            package_id: "a".repeat(64), repository_id: "github:owner/repo".into(),
            source_revision: "b".repeat(40), assembly_sha256: "c".repeat(64),
            rust_artifact_sha256: "d".repeat(64), full_pipeline_run_id: "pipeline-1".into(),
            mirror_run_id: "mirror-1".into(), eligible: true, trusted: true,
            all_mirrors_verified: true, full_pipeline_verified: true, rust_build_verified: true,
        }
    }
    fn valid_meta() -> MetapackageDescriptor {
        MetapackageDescriptor {
            schema_version: 1, format: "bdfs-meta-mirror-metapackage-v1".into(),
            metapackage_id: "e".repeat(64), collection_id: "kde.neon.core".into(),
            display_name: "KDE Neon Core".into(), component_package_ids: vec!["a".repeat(64)],
            component_set_sha256: "f".repeat(64), all_components_verified: true,
            published: false, namespace_mutated: false,
        }
    }
    #[test] fn accepts_complete_verified_package() { assert_eq!(validate_package(&valid()), Ok(())); }
    #[test] fn rejects_partial_mirror_run() {
        let mut p=valid(); p.all_mirrors_verified=false;
        assert_eq!(validate_package(&p),Err(ValidationError::MirrorsIncomplete));
    }
    #[test] fn rejects_untrusted_evidence() {
        let mut p=valid(); p.trusted=false;
        assert_eq!(validate_package(&p),Err(ValidationError::UntrustedEvidence));
    }
    #[test] fn rejects_non_rust_build() {
        let mut p=valid(); p.rust_build_verified=false;
        assert_eq!(validate_package(&p),Err(ValidationError::RustBuildUnverified));
    }
    #[test] fn rejects_unverified_full_pipeline() {
        let mut p=valid(); p.full_pipeline_verified=false;
        assert_eq!(validate_package(&p),Err(ValidationError::FullPipelineUnverified));
    }
    #[test] fn rejects_missing_repository_identity() {
        let mut p=valid(); p.repository_id.clear();
        assert_eq!(validate_package(&p),Err(ValidationError::MissingRepositoryIdentity));
    }
    #[test] fn rejects_malformed_revision() {
        let mut p=valid(); p.source_revision="short".into();
        assert_eq!(validate_package(&p),Err(ValidationError::InvalidSourceRevision));
    }
    #[test] fn accepts_verified_metapackage() {
        assert_eq!(validate_metapackage(&valid_meta(), &[valid()]), Ok(()));
    }
    #[test] fn rejects_metapackage_with_blocked_component() {
        let mut p=valid(); p.trusted=false;
        assert_eq!(validate_metapackage(&valid_meta(), &[p]),Err(ValidationError::ComponentNotEligible));
    }
    #[test] fn rejects_metapackage_with_missing_component() {
        let mut m=valid_meta(); m.component_package_ids.push("9".repeat(64));
        assert_eq!(validate_metapackage(&m, &[valid()]),Err(ValidationError::ComponentInventoryMismatch));
    }
    #[test] fn rejects_duplicate_metapackage_component() {
        let mut m=valid_meta(); m.component_package_ids.push("a".repeat(64));
        assert_eq!(validate_metapackage(&m, &[valid(), valid()]),Err(ValidationError::DuplicateComponent));
    }
    #[test] fn rejects_duplicate_component_inventory() {
        let mut m=valid_meta(); m.component_package_ids.push("9".repeat(64));
        assert_eq!(validate_metapackage(&m, &[valid(), valid()]),Err(ValidationError::DuplicateComponent));
    }
    #[test] fn rejects_published_metapackage() {
        let mut m=valid_meta(); m.published=true;
        assert_eq!(validate_metapackage(&m, &[valid()]),Err(ValidationError::PublicationForbidden));
    }
    #[test] fn rejects_incomplete_metapackage_trust() {
        let mut m=valid_meta(); m.all_components_verified=false;
        assert_eq!(validate_metapackage(&m, &[valid()]),Err(ValidationError::ComponentsNotVerified));
    }
}
