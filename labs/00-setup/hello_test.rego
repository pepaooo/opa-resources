package lab00.hello_test

import data.lab00.hello

test_greeting_uses_input_name if {
	hello.greeting == "hello, Ardent IAM" with input as {"name": "Ardent IAM"}
}
