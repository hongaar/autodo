## MODIFIED Requirements

### Requirement: CON-002 Each connection declares its host
A connection SHALL talk only to the host of its base URL, or to the hosts and host suffixes it declares. Every request the connection's client makes to any other host, including a redirect target, SHALL be refused before any byte is sent to that host.

#### Scenario: CON-002.a Another host is refused
- **GIVEN** a connection declaring `llm.example.com`
- **WHEN** its client is asked to send a request to `other.example.net`
- **THEN** the request SHALL fail as refused, and a server listening as `other.example.net` SHALL receive nothing

#### Scenario: CON-002.b Redirects to another host are refused
- **GIVEN** a connection declaring `llm.example.com` whose server answers with a redirect to `other.example.net`
- **WHEN** the connection makes a call
- **THEN** the redirect SHALL NOT be followed and the call SHALL fail as refused

#### Scenario: CON-002.c Declared hosts are listed
- **GIVEN** connections declaring `llm.example.com` and `host.containers.internal`
- **WHEN** the connections are listed
- **THEN** each SHALL name its host

#### Scenario: CON-002.d A declared suffix
- **GIVEN** a connection declaring the suffix `.relay.example.com`
- **WHEN** its proxy is asked for `derp3.relay.example.com` and for `relay.example.com.other.example.net`
- **THEN** the first SHALL be tunnelled and the second refused
