const rsa = { generate: (bits) => ({ bits }) };
rsa.generate(2048);

const x = require('something-else');
x.rsa();

function rsa_helper() {
  return 'rsa';
}
rsa_helper();
