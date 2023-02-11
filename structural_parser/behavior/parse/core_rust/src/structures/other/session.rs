use std::collections::HashMap;
use crate::other::config::Config;
use crate::State;

#[derive(PartialEq, Eq, Debug)]
pub struct Session {
    // Hits maps strings to integers
    pub hits: HashMap<String, i32>,
}

impl Session {
    pub fn new() -> Session {
        Session {
            hits: HashMap::new(),
        }
    }

    pub fn register_hit(&mut self, key: &str) {
        // let count = self.hits.get(key).unwrap_or(&0);
        // self.hits.insert(key.to_string(), count + 1);
    }

    pub fn pretty_print(&self) {
        println!("Hits:");
        for (key, value) in self.hits.iter() {
            println!("{}: {}", key, value);
        }
    }
}
