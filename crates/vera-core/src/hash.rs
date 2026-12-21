use serde::Serialize;
use serde_json::{Map, Number, Value};
use sha2::{Digest, Sha256};

use crate::CoreError;

fn finite_number(value: f64) -> Result<Number, CoreError> {
    if !value.is_finite() {
        return Err(CoreError::Invalid(
            "non-finite floats are not canonical evidence".into(),
        ));
    }
    Number::from_f64(value).ok_or_else(|| CoreError::Invalid("invalid JSON float".into()))
}

/// Converts through a typed representation so NaN and infinity remain visible
/// long enough to be rejected recursively instead of becoming JSON `null`.
fn to_canonical_json(value: serde_value::Value) -> Result<Value, CoreError> {
    use serde_value::Value as V;

    Ok(match value {
        V::Bool(value) => Value::Bool(value),
        V::U8(value) => Value::from(value),
        V::U16(value) => Value::from(value),
        V::U32(value) => Value::from(value),
        V::U64(value) => Value::from(value),
        V::I8(value) => Value::from(value),
        V::I16(value) => Value::from(value),
        V::I32(value) => Value::from(value),
        V::I64(value) => Value::from(value),
        V::F32(value) => Value::Number(finite_number(value.into())?),
        V::F64(value) => Value::Number(finite_number(value)?),
        V::Char(value) => Value::String(value.to_string()),
        V::String(value) => Value::String(value),
        V::Unit | V::Option(None) => Value::Null,
        V::Option(Some(value)) | V::Newtype(value) => to_canonical_json(*value)?,
        V::Seq(values) => Value::Array(
            values
                .into_iter()
                .map(to_canonical_json)
                .collect::<Result<_, _>>()?,
        ),
        V::Map(values) => {
            let mut object = Map::new();
            for (key, value) in values {
                let V::String(key) = key else {
                    return Err(CoreError::Invalid(
                        "canonical JSON object keys must be strings".into(),
                    ));
                };
                object.insert(key, to_canonical_json(value)?);
            }
            Value::Object(object)
        }
        V::Bytes(values) => Value::Array(values.into_iter().map(Value::from).collect()),
    })
}

/// Serializes a value using the repository's canonical JSON convention.
/// Object keys are sorted and non-finite floats are rejected recursively.
pub fn canonical_bytes<T: Serialize>(value: &T) -> Result<Vec<u8>, CoreError> {
    let typed = serde_value::to_value(value).map_err(|error| {
        CoreError::Invalid(format!("canonical typed serialization failed: {error}"))
    })?;
    serde_json::to_vec(&to_canonical_json(typed)?).map_err(CoreError::from)
}

pub fn hash_bytes(domain: &str, payload: &[u8]) -> String {
    let mut hasher = Sha256::new();
    hasher.update((domain.len() as u64).to_be_bytes());
    hasher.update(domain.as_bytes());
    hasher.update((payload.len() as u64).to_be_bytes());
    hasher.update(payload);
    format!("{:x}", hasher.finalize())
}

/// Produces a domain-separated SHA-256 content hash.
pub fn content_hash<T: Serialize>(value: &T) -> Result<String, CoreError> {
    Ok(hash_bytes("VERA/OBJECT/V1", &canonical_bytes(value)?))
}

#[cfg(test)]
mod tests {
    use serde_json::json;

    use super::*;

    #[test]
    fn hashing_is_deterministic_and_domain_separated() {
        let value = json!({"b": 2, "a": 1});
        let first = canonical_bytes(&value).unwrap();
        let second = canonical_bytes(&value).unwrap();
        assert_eq!(first, second);
        assert_ne!(hash_bytes("VERA/A", &first), hash_bytes("VERA/B", &first));
    }

    #[test]
    fn non_finite_values_are_rejected_recursively() {
        let error = canonical_bytes(&vec![f64::NAN, f64::INFINITY]).unwrap_err();
        assert!(error.to_string().contains("non-finite floats"));
    }
}
