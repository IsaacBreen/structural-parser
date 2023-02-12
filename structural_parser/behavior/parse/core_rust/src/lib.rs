#[macro_use]
extern crate assert_matches;

use pyo3::prelude::*;

pub use structures::other::state::ImmutableState;
pub use structures::*;

pub mod structures;

/// A Python module implemented in Rust.
#[pymodule]
fn core_rust(_py: Python, m: &PyModule) -> PyResult<()> {
    m.add_class::<structures::combinator::combinators::Sequence>()?;
    m.add_class::<structures::combinator::combinators::Repeat>()?;
    m.add_class::<structures::combinator::combinators::Choice>()?;

    m.add_class::<structures::terminal::terminals::Literal>()?;
    m.add_class::<structures::terminal::terminals::Regex>()?;
    m.add_class::<structures::terminal::terminals::NoneProxy>()?;

    m.add_class::<structures::other::parseresult::ParseResult>()?;
    m.add_class::<structures::other::postponed_init::PostponedInit>()?;
    m.add_class::<structures::other::controlflowmanager::ControlFlowManagerImmutableState>()?;

    m.add_function(wrap_pyfunction!(structures::parse::parse, m)?)?;

    Ok(())
}
