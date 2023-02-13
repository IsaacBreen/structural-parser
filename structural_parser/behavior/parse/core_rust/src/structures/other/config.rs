use std::collections::HashMap;

use crate::base_traits::{Combinator, Id};

pub struct Config {
    pub(crate) string: String,
    pub(crate) symbol_table: HashMap<Id, Box<dyn Combinator>>,
}

impl Config {
    pub(crate) fn new(string: String) -> Self {
        Config {
            string,
            symbol_table: HashMap::new(),
        }
    }
}
