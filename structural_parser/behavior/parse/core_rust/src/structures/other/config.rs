use crate::base_traits::{Combinator, Id};
use std::collections::HashMap;

pub struct Config<Subject> {
    pub(crate) string: Subject,
    pub(crate) symbol_table: HashMap<Id, Box<dyn Combinator<Subject>>>,
}

impl<Subject> Config<Subject> {
    pub(crate) fn new(string: Subject) -> Self {
        Config { string, symbol_table: HashMap::new() }
    }
}
