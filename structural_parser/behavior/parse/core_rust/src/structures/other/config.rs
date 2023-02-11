use std::arch::aarch64::uint64x1_t;
use std::collections::HashMap;
use crate::base_traits::Combinator;

pub struct Config {
    pub(crate) symbol_table: HashMap<u64, Box<dyn Combinator>>,
}

impl Config {
    pub(crate) fn new() -> Self {
        Config {
            symbol_table: HashMap::new(),
        }
    }
}