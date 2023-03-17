//#![feature(box_syntax)]

#[global_allocator]
static GLOBAL: mimalloc::MiMalloc = mimalloc::MiMalloc;

extern crate assert_matches;

use pyo3::prelude::*;
pub use structures::other::state::ImmutableState;
pub use structures::*;

pub mod structures;

/// A Python module implemented in Rust.
#[pymodule]
fn core_rust(_py: Python, m: &PyModule) -> PyResult<()> {
    //m.add_class::<python_integration::combinators::Sequence>()?;
    //m.add_class::<python_integration::combinators::Repeat>()?;
    //m.add_class::<python_integration::combinators::Choice>()?;
    //
    //m.add_class::<python_integration::terminals::Literal>()?;
    //m.add_class::<python_integration::terminals::Regex>()?;
    //m.add_class::<python_integration::none::NoneProxy>()?;
    //
    //m.add_class::<other::parseresult::ParseResult>()?;
    //m.add_class::<other::postponed_init::PostponedInit>()?;
    //m.add_class::<other::controlflowmanager::ControlFlowManagerImmutableState>()?;
    //
    //m.add_function(wrap_pyfunction!(structures::parse::parse, m)?)?;

    Ok(())
}
