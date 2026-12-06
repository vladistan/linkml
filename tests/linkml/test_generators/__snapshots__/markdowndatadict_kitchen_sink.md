
# KITCHEN_SINK


**metamodel version:** 1.12.0

**version:** None


Kitchen Sink Schema

This schema does not do anything useful. It exists to test all features of linkml.

This particular text field exists to demonstrate markdown within a text field:

Lists:

   * a
   * b
   * c

And links, e.g to [Person](Person.md)


## Class Diagram

```mermaid
classDiagram
Concept <|-- DiagnosisConcept
Concept <|-- ProcedureConcept
Event <|-- BirthEvent
Event <|-- EmploymentEvent
Event <|-- MarriageEvent
Event <|-- MedicalEvent
Organization <|-- Company
Relationship <|-- FamilialRelationship
class_with_spaces <|-- subclass_test
subclass_test <|-- Sub_sub_class_2
subclass_test <|-- tub_sub_class_1
```

## ERD Diagrams


### Component 1 (Address, AnyObject, BirthEvent...)

```mermaid
erDiagram
Activity {
    string id  
    string description  
    date ended_at_time  
    date started_at_time  
    string used  
}
Address {
    decimal altitude  
    string city  
    string street  
}
Agent {
    string id  
}
AnyObject {

}
BirthEvent {
    date ended_at_time  
    boolean is_current  
    date started_at_time  
}
CodeSystem {
    string id  
    string name  
    LongEnum long_id  
}
Company {
    string id  
    string name  
    stringList aliases  
}
Concept {
    string id  
    string name  
}
Dataset {

}
DiagnosisConcept {
    string id  
    string name  
}
EmploymentEvent {
    string type  
    date ended_at_time  
    boolean is_current  
    date started_at_time  
}
Event {
    date ended_at_time  
    boolean is_current  
    date started_at_time  
}
FamilialRelationship {
    CordialnessEnum cordialness  
    FamilialRelationshipType type  
    date ended_at_time  
    date started_at_time  
}
MarriageEvent {
    date ended_at_time  
    boolean is_current  
    date started_at_time  
}
MedicalEvent {
    date ended_at_time  
    boolean is_current  
    date started_at_time  
}
Person {
    string id  
    string name  
    integer age_in_years  
    LifeStatusEnum is_living  
    string species_name  
    integer stomach_count  
    stringList aliases  
}
Place {
    string id  
    string name  
    stringList aliases  
}
ProcedureConcept {
    string id  
    string name  
}

Activity }o--|o Activity : "was informed by"
Activity }o--|o Agent : "was associated with"
Agent }o--|o Activity : "was informed by"
Agent }o--|o Agent : "acted on behalf of"
BirthEvent }o--|o AnyObject : "metadata"
BirthEvent }o--|o Place : "in location"
Company }o--|o Person : "ceo"
Concept }o--|o CodeSystem : "in code system"
Dataset ||--}o Activity : "activities"
Dataset ||--}o CodeSystem : "code systems"
Dataset ||--}o Company : "companies"
Dataset ||--}o Person : "persons"
Dataset }o--|o AnyObject : "metadata"
DiagnosisConcept }o--|o CodeSystem : "in code system"
EmploymentEvent }o--|o AnyObject : "metadata"
EmploymentEvent }o--|o Company : "employed at"
Event }o--|o AnyObject : "metadata"
FamilialRelationship }o--|| Person : "related to"
MarriageEvent }o--|o AnyObject : "metadata"
MarriageEvent }o--|o Person : "married to"
MarriageEvent }o--|o Place : "in location"
MedicalEvent }o--|o AnyObject : "metadata"
MedicalEvent }o--|o DiagnosisConcept : "diagnosis"
MedicalEvent }o--|o Place : "in location"
MedicalEvent }o--|o ProcedureConcept : "procedure"
Person ||--}o Address : "addresses"
Person ||--}o EmploymentEvent : "has employment history"
Person ||--}o FamilialRelationship : "has familial relationships"
Person ||--}o MedicalEvent : "has medical history"
Person }o--|o BirthEvent : "has birth event"
ProcedureConcept }o--|o CodeSystem : "in code system"

```

### Component 2 (Sub sub class 2, class with spaces, subclass test...)

```mermaid
erDiagram
ClassWithSpaces {
    string slot_with_space_1  
}
SubSubClass2 {
    string slot_with_space_1  
}
SubclassTest {
    string slot_with_space_1  
}
TubSubClass1 {
    string slot_with_space_1  
}

SubSubClass2 }o--|o ClassWithSpaces : "slot with space 2"
SubclassTest }o--|o ClassWithSpaces : "slot with space 2"
TubSubClass1 }o--|o ClassWithSpaces : "slot with space 2"

```

## Base Classes


Foundational classes in the hierarchy (root classes and direct children of Thing):

| Class | Description |
| --- | --- |
| [Concept](#concept) |  |
| [Event](#event) |  |
| [Organization](#organization) | An organization. This description includes newlines ## Markdown headers * and * a * list |
| [Relationship](#relationship) |  |
| [ClassWithSpaces](#classwithspaces) |  |

## Standalone Classes


These classes are completely isolated with no relationships and are not used as base classes:

| Class | Description |
| --- | --- |
| [AnyOfClasses](#anyofclasses) |  |
| [AnyOfEnums](#anyofenums) |  |
| [AnyOfMix](#anyofmix) |  |
| [AnyOfSimpleType](#anyofsimpletype) |  |
| [EqualsString](#equalsstring) |  |
| [EqualsStringIn](#equalsstringin) |  |
| [FakeClass](#fakeclass) |  |

## Abstract Classes


### Friend




#### Attributes

| Name | Cardinality: | Type | Description |
| --- | --- | --- | --- |
| **[name](#slot-name)** | <sub>0..1</sub> | string |  |




## Classes


### Dataset



```mermaid
erDiagram
Activity {

}
AnyObject {

}
CodeSystem {

}
Company {

}
Dataset {

}
Person {

}

Activity }o--|o Activity : "was informed by"
Activity }o--|o Agent : "was associated with"
Company }o--|o Person : "ceo"
Dataset ||--}o Activity : "activities"
Dataset ||--}o CodeSystem : "code systems"
Dataset ||--}o Company : "companies"
Dataset ||--}o Person : "persons"
Dataset }o--|o AnyObject : "metadata"
Person ||--}o Address : "addresses"
Person ||--}o EmploymentEvent : "has employment history"
Person ||--}o FamilialRelationship : "has familial relationships"
Person ||--}o MedicalEvent : "has medical history"
Person }o--|o BirthEvent : "has birth event"
style Dataset fill:#fde68a,stroke:#b45309,stroke-width:3px
```

#### Attributes

| Name | Cardinality: | Type | Description |
| --- | --- | --- | --- |
| **[activities](#slot-dataset__activities)** | <sub>0..\*</sub> | [Activity](#activity) |  |
| **[code systems](#slot-dataset__code_systems)** | <sub>0..\*</sub> | [CodeSystem](#codesystem) |  |
| **[companies](#slot-dataset__companies)** | <sub>0..\*</sub> | [Company](#company) |  |
| **[metadata](#slot-metadata)** | <sub>0..1</sub> | [AnyObject](#anyobject) | Example of a slot that has an unconstrained range |
| **[persons](#slot-dataset__persons)** | <sub>0..\*</sub> | [Person](#person) |  |




### Person

A person, living or dead

```mermaid
erDiagram
Address {

}
BirthEvent {

}
Company {

}
Dataset {

}
EmploymentEvent {

}
FamilialRelationship {

}
MarriageEvent {

}
MedicalEvent {

}
Person {

}

BirthEvent }o--|o AnyObject : "metadata"
BirthEvent }o--|o Place : "in location"
Company }o--|o Person : "ceo"
Dataset ||--}o Activity : "activities"
Dataset ||--}o CodeSystem : "code systems"
Dataset ||--}o Company : "companies"
Dataset ||--}o Person : "persons"
Dataset }o--|o AnyObject : "metadata"
EmploymentEvent }o--|o AnyObject : "metadata"
EmploymentEvent }o--|o Company : "employed at"
FamilialRelationship }o--|| Person : "related to"
MarriageEvent }o--|o AnyObject : "metadata"
MarriageEvent }o--|o Person : "married to"
MarriageEvent }o--|o Place : "in location"
MedicalEvent }o--|o AnyObject : "metadata"
MedicalEvent }o--|o DiagnosisConcept : "diagnosis"
MedicalEvent }o--|o Place : "in location"
MedicalEvent }o--|o ProcedureConcept : "procedure"
Person ||--}o Address : "addresses"
Person ||--}o EmploymentEvent : "has employment history"
Person ||--}o FamilialRelationship : "has familial relationships"
Person ||--}o MedicalEvent : "has medical history"
Person }o--|o BirthEvent : "has birth event"
style Person fill:#fde68a,stroke:#b45309,stroke-width:3px
```

### Identifier prefixes

 * P

#### Attributes

| Name | Cardinality: | Type | Description |
| --- | --- | --- | --- |
| **[id](#slot-id)** | <sub>1..1</sub> | string |  |
| **[name](#slot-person_name)** | <sub>0..1</sub> | string |  |
| **[has medical history](#slot-has medical history)** | <sub>0..\*</sub> | [MedicalEvent](#medicalevent) |  |
| **[has employment history](#slot-has employment history)** | <sub>0..\*</sub> | [EmploymentEvent](#employmentevent) |  |
| **[addresses](#slot-addresses)** | <sub>0..\*</sub> | [Address](#address) |  |
| **[age in years](#slot-age in years)** | <sub>0..1</sub> | integer | number of years since birth |
| **[has birth event](#slot-has birth event)** | <sub>0..1</sub> | [BirthEvent](#birthevent) |  |
| **[has familial relationships](#slot-has familial relationships)** | <sub>0..\*</sub> | [FamilialRelationship](#familialrelationship) |  |
| **[is_living](#slot-person__is_living)** | <sub>0..1</sub> | [LifeStatusEnum](#lifestatusenum) |  |
| **[species name](#slot-person_species name)** | <sub>0..1</sub> | string |  |
| **[stomach count](#slot-person_stomach count)** | <sub>0..1</sub> | integer |  |
| **Mixin:&nbsp;[HasAliases](#hasaliases)** |  |  |  |
| **[aliases](#slot-hasaliases__aliases)** | <sub>0..\*</sub> | string |  |

#### Uses

 *  mixin: [HasAliases](#hasaliases)

#### Referenced by:

 *  **[FamilialRelationship](#familialrelationship)** : related to  <sub>1..1</sub> 
 *  **[Company](#company)** : company__ceo  <sub>0..1</sub> 
 *  **[Dataset](#dataset)** : dataset__persons  <sub>0..\*</sub> 
 *  **[MarriageEvent](#marriageevent)** : married to  <sub>0..1</sub> 




### Organization

An organization.

This description
includes newlines

## Markdown headers

 * and
 * a
 * list


#### Local class diagram

```mermaid
classDiagram
Organization <|-- Company
Organization ..> HasAliases
style Organization fill:#fde68a,stroke:#b45309,stroke-width:3px
```

### Identifier prefixes

 * ROR

#### Attributes

| Name | Cardinality: | Type | Description |
| --- | --- | --- | --- |
| **[id](#slot-id)** | <sub>1..1</sub> | string |  |
| **[name](#slot-name)** | <sub>0..1</sub> | string |  |
| **Mixin:&nbsp;[HasAliases](#hasaliases)** |  |  |  |
| **[aliases](#slot-hasaliases__aliases)** | <sub>0..\*</sub> | string |  |

#### Children

 * [Company](#company)

#### Uses

 *  mixin: [HasAliases](#hasaliases)




### FamilialRelationship



```mermaid
erDiagram
FamilialRelationship {

}
Person {

}

FamilialRelationship }o--|| Person : "related to"
Person ||--}o Address : "addresses"
Person ||--}o EmploymentEvent : "has employment history"
Person ||--}o FamilialRelationship : "has familial relationships"
Person ||--}o MedicalEvent : "has medical history"
Person }o--|o BirthEvent : "has birth event"
style FamilialRelationship fill:#fde68a,stroke:#b45309,stroke-width:3px
```

#### Attributes

| Name | Cardinality: | Type | Description |
| --- | --- | --- | --- |
| **[cordialness](#slot-familialrelationship_cordialness)** | <sub>0..1</sub> | [CordialnessEnum](#cordialnessenum) |  |
| **Inherited from:&nbsp;[Relationship](#relationship)** |  |  |  |
| **[ended at time](#slot-ended at time)** | <sub>0..1</sub> | date |  |
| **[started at time](#slot-started at time)** | <sub>0..1</sub> | date |  |
| **[related to](#slot-familialrelationship_related to)** *(narrowed as required, to Person)* | <sub>1..1</sub> | [Person](#person) |  |
| **[type](#slot-familialrelationship_type)** *(narrowed as required, to FamilialRelationshipType)* | <sub>1..1</sub> | [FamilialRelationshipType](#familialrelationshiptype) |  |

#### Parents

 * [Relationship](#relationship)

#### Referenced by:

 *  **[Person](#person)** : has familial relationships  <sub>0..\*</sub> 




### EmploymentEvent



```mermaid
erDiagram
AnyObject {

}
Company {

}
EmploymentEvent {

}
Person {

}

Company }o--|o Person : "ceo"
EmploymentEvent }o--|o AnyObject : "metadata"
EmploymentEvent }o--|o Company : "employed at"
Person ||--}o Address : "addresses"
Person ||--}o EmploymentEvent : "has employment history"
Person ||--}o FamilialRelationship : "has familial relationships"
Person ||--}o MedicalEvent : "has medical history"
Person }o--|o BirthEvent : "has birth event"
style EmploymentEvent fill:#fde68a,stroke:#b45309,stroke-width:3px
```

#### Attributes

| Name | Cardinality: | Type | Description |
| --- | --- | --- | --- |
| **[employed at](#slot-employed at)** | <sub>0..1</sub> | [Company](#company) |  |
| **[type](#slot-employmentevent_type)** | <sub>0..1</sub> | string |  |
| **Inherited from:&nbsp;[Event](#event)** |  |  |  |
| **[ended at time](#slot-ended at time)** | <sub>0..1</sub> | date |  |
| **[is current](#slot-is current)** | <sub>0..1</sub> | boolean |  |
| **[metadata](#slot-metadata)** | <sub>0..1</sub> | [AnyObject](#anyobject) | Example of a slot that has an unconstrained range |
| **[started at time](#slot-started at time)** | <sub>0..1</sub> | date |  |

#### Parents

 * [Event](#event)

#### Referenced by:

 *  **[Person](#person)** : has employment history  <sub>0..\*</sub> 




### Address



```mermaid
erDiagram
Address {

}
Person {

}

Person ||--}o Address : "addresses"
Person ||--}o EmploymentEvent : "has employment history"
Person ||--}o FamilialRelationship : "has familial relationships"
Person ||--}o MedicalEvent : "has medical history"
Person }o--|o BirthEvent : "has birth event"
style Address fill:#fde68a,stroke:#b45309,stroke-width:3px
```

#### Attributes

| Name | Cardinality: | Type | Description |
| --- | --- | --- | --- |
| **[altitude](#slot-altitude)** | <sub>0..1</sub> | decimal |  |
| **[city](#slot-city)** | <sub>0..1</sub> | string |  |
| **[street](#slot-street)** | <sub>0..1</sub> | string |  |

#### Referenced by:

 *  **[Person](#person)** : addresses  <sub>0..\*</sub> 




### AnyObject

Example of unconstrained class

```mermaid
erDiagram
AnyObject {

}
Dataset {

}
Event {

}

Dataset ||--}o Activity : "activities"
Dataset ||--}o CodeSystem : "code systems"
Dataset ||--}o Company : "companies"
Dataset ||--}o Person : "persons"
Dataset }o--|o AnyObject : "metadata"
Event }o--|o AnyObject : "metadata"
style AnyObject fill:#fde68a,stroke:#b45309,stroke-width:3px
```

This class has no attributes


#### Referenced by:

 *  **[Dataset](#dataset)** : metadata  <sub>0..1</sub> 
 *  **[Event](#event)** : metadata  <sub>0..1</sub> 




### AnyOfClasses




#### Attributes

| Name | Cardinality: | Type | Description |
| --- | --- | --- | --- |
| **[attribute2](#slot-anyofclasses__attribute2)** | <sub>0..1</sub> | string |  |




### AnyOfEnums




#### Attributes

| Name | Cardinality: | Type | Description |
| --- | --- | --- | --- |
| **[attribute3](#slot-anyofenums__attribute3)** | <sub>0..1</sub> | string |  |




### AnyOfMix




#### Attributes

| Name | Cardinality: | Type | Description |
| --- | --- | --- | --- |
| **[attribute4](#slot-anyofmix__attribute4)** | <sub>0..1</sub> | string |  |




### AnyOfSimpleType




#### Attributes

| Name | Cardinality: | Type | Description |
| --- | --- | --- | --- |
| **[attribute1](#slot-anyofsimpletype__attribute1)** | <sub>0..1</sub> | string |  |




### BirthEvent



```mermaid
erDiagram
AnyObject {

}
BirthEvent {

}
Person {

}
Place {

}

BirthEvent }o--|o AnyObject : "metadata"
BirthEvent }o--|o Place : "in location"
Person ||--}o Address : "addresses"
Person ||--}o EmploymentEvent : "has employment history"
Person ||--}o FamilialRelationship : "has familial relationships"
Person ||--}o MedicalEvent : "has medical history"
Person }o--|o BirthEvent : "has birth event"
style BirthEvent fill:#fde68a,stroke:#b45309,stroke-width:3px
```

#### Attributes

| Name | Cardinality: | Type | Description |
| --- | --- | --- | --- |
| **[in location](#slot-in location)** | <sub>0..1</sub> | [Place](#place) |  |
| **Inherited from:&nbsp;[Event](#event)** |  |  |  |
| **[ended at time](#slot-ended at time)** | <sub>0..1</sub> | date |  |
| **[is current](#slot-is current)** | <sub>0..1</sub> | boolean |  |
| **[metadata](#slot-metadata)** | <sub>0..1</sub> | [AnyObject](#anyobject) | Example of a slot that has an unconstrained range |
| **[started at time](#slot-started at time)** | <sub>0..1</sub> | date |  |

#### Parents

 * [Event](#event)

#### Referenced by:

 *  **[Person](#person)** : has birth event  <sub>0..1</sub> 




### CodeSystem



```mermaid
erDiagram
CodeSystem {

}
Concept {

}
Dataset {

}

Concept }o--|o CodeSystem : "in code system"
Dataset ||--}o Activity : "activities"
Dataset ||--}o CodeSystem : "code systems"
Dataset ||--}o Company : "companies"
Dataset ||--}o Person : "persons"
Dataset }o--|o AnyObject : "metadata"
style CodeSystem fill:#fde68a,stroke:#b45309,stroke-width:3px
```

#### Attributes

| Name | Cardinality: | Type | Description |
| --- | --- | --- | --- |
| **[id](#slot-id)** | <sub>1..1</sub> | string |  |
| **[name](#slot-name)** | <sub>0..1</sub> | string |  |
| **[long_id](#slot-long_id)** | <sub>0..1</sub> | [LongEnum](#longenum) |  |

#### Referenced by:

 *  **[Dataset](#dataset)** : dataset__code_systems  <sub>0..\*</sub> 
 *  **[Concept](#concept)** : in code system  <sub>0..1</sub> 




### Company



```mermaid
erDiagram
Company {

}
Dataset {

}
EmploymentEvent {

}
Person {

}

Company }o--|o Person : "ceo"
Dataset ||--}o Activity : "activities"
Dataset ||--}o CodeSystem : "code systems"
Dataset ||--}o Company : "companies"
Dataset ||--}o Person : "persons"
Dataset }o--|o AnyObject : "metadata"
EmploymentEvent }o--|o AnyObject : "metadata"
EmploymentEvent }o--|o Company : "employed at"
Person ||--}o Address : "addresses"
Person ||--}o EmploymentEvent : "has employment history"
Person ||--}o FamilialRelationship : "has familial relationships"
Person ||--}o MedicalEvent : "has medical history"
Person }o--|o BirthEvent : "has birth event"
style Company fill:#fde68a,stroke:#b45309,stroke-width:3px
```

#### Attributes

| Name | Cardinality: | Type | Description |
| --- | --- | --- | --- |
| **[ceo](#slot-company__ceo)** | <sub>0..1</sub> | [Person](#person) |  |
| **Inherited from:&nbsp;[Organization](#organization)** |  |  |  |
| **[id](#slot-id)** | <sub>1..1</sub> | string |  |
| **[name](#slot-name)** | <sub>0..1</sub> | string |  |
| **Mixin:&nbsp;[HasAliases](#hasaliases)** |  |  |  |
| **[aliases](#slot-hasaliases__aliases)** | <sub>0..\*</sub> | string |  |

#### Parents

 * [Organization](#organization) (also [HasAliases](#hasaliases)) - An organization.

#### Referenced by:

 *  **[Dataset](#dataset)** : dataset__companies  <sub>0..\*</sub> 
 *  **[EmploymentEvent](#employmentevent)** : employed at  <sub>0..1</sub> 




### Concept



```mermaid
erDiagram
CodeSystem {

}
Concept {

}

Concept }o--|o CodeSystem : "in code system"
style Concept fill:#fde68a,stroke:#b45309,stroke-width:3px
```

### Identifier prefixes

 * CODE

#### Attributes

| Name | Cardinality: | Type | Description |
| --- | --- | --- | --- |
| **[id](#slot-id)** | <sub>1..1</sub> | string |  |
| **[name](#slot-name)** | <sub>0..1</sub> | string |  |
| **[in code system](#slot-in code system)** | <sub>0..1</sub> | [CodeSystem](#codesystem) |  |

#### Children

 * [DiagnosisConcept](#diagnosisconcept)
 * [ProcedureConcept](#procedureconcept)




### DiagnosisConcept



```mermaid
erDiagram
CodeSystem {

}
DiagnosisConcept {

}
MedicalEvent {

}

DiagnosisConcept }o--|o CodeSystem : "in code system"
MedicalEvent }o--|o AnyObject : "metadata"
MedicalEvent }o--|o DiagnosisConcept : "diagnosis"
MedicalEvent }o--|o Place : "in location"
MedicalEvent }o--|o ProcedureConcept : "procedure"
style DiagnosisConcept fill:#fde68a,stroke:#b45309,stroke-width:3px
```

#### Attributes

| Name | Cardinality: | Type | Description |
| --- | --- | --- | --- |
| **Inherited from:&nbsp;[Concept](#concept)** |  |  |  |
| **[id](#slot-id)** | <sub>1..1</sub> | string |  |
| **[name](#slot-name)** | <sub>0..1</sub> | string |  |
| **[in code system](#slot-in code system)** | <sub>0..1</sub> | [CodeSystem](#codesystem) |  |

#### Parents

 * [Concept](#concept)

#### Referenced by:

 *  **[MedicalEvent](#medicalevent)** : diagnosis  <sub>0..1</sub> 




### EqualsString




#### Attributes

| Name | Cardinality: | Type | Description |
| --- | --- | --- | --- |
| **[attribute5](#slot-equalsstring__attribute5)** | <sub>0..1</sub> | string |  |




### EqualsStringIn




#### Attributes

| Name | Cardinality: | Type | Description |
| --- | --- | --- | --- |
| **[attribute6](#slot-equalsstringin__attribute6)** | <sub>0..1</sub> | string |  |




### Event



```mermaid
erDiagram
AnyObject {

}
Event {

}

Event }o--|o AnyObject : "metadata"
style Event fill:#fde68a,stroke:#b45309,stroke-width:3px
```

#### Attributes

| Name | Cardinality: | Type | Description |
| --- | --- | --- | --- |
| **[ended at time](#slot-ended at time)** | <sub>0..1</sub> | date |  |
| **[is current](#slot-is current)** | <sub>0..1</sub> | boolean |  |
| **[metadata](#slot-metadata)** | <sub>0..1</sub> | [AnyObject](#anyobject) | Example of a slot that has an unconstrained range |
| **[started at time](#slot-started at time)** | <sub>0..1</sub> | date |  |

#### Children

 * [BirthEvent](#birthevent)
 * [EmploymentEvent](#employmentevent)
 * [MarriageEvent](#marriageevent)
 * [MedicalEvent](#medicalevent)




### ~~FakeClass~~ _(deprecated)_




#### Attributes

| Name | Cardinality: | Type | Description |
| --- | --- | --- | --- |
| **[test_attribute](#slot-fakeclass__test_attribute)** | <sub>0..1</sub> | string |  |




### MarriageEvent



```mermaid
erDiagram
AnyObject {

}
MarriageEvent {

}
Person {

}
Place {

}

MarriageEvent }o--|o AnyObject : "metadata"
MarriageEvent }o--|o Person : "married to"
MarriageEvent }o--|o Place : "in location"
Person ||--}o Address : "addresses"
Person ||--}o EmploymentEvent : "has employment history"
Person ||--}o FamilialRelationship : "has familial relationships"
Person ||--}o MedicalEvent : "has medical history"
Person }o--|o BirthEvent : "has birth event"
style MarriageEvent fill:#fde68a,stroke:#b45309,stroke-width:3px
```

#### Attributes

| Name | Cardinality: | Type | Description |
| --- | --- | --- | --- |
| **[married to](#slot-married to)** | <sub>0..1</sub> | [Person](#person) |  |
| **Inherited from:&nbsp;[Event](#event)** |  |  |  |
| **[ended at time](#slot-ended at time)** | <sub>0..1</sub> | date |  |
| **[is current](#slot-is current)** | <sub>0..1</sub> | boolean |  |
| **[metadata](#slot-metadata)** | <sub>0..1</sub> | [AnyObject](#anyobject) | Example of a slot that has an unconstrained range |
| **[started at time](#slot-started at time)** | <sub>0..1</sub> | date |  |
| **Mixin:&nbsp;[WithLocation](#withlocation)** |  |  |  |
| **[in location](#slot-in location)** | <sub>0..1</sub> | [Place](#place) |  |

#### Parents

 * [Event](#event)

#### Uses

 *  mixin: [WithLocation](#withlocation)




### MedicalEvent



```mermaid
erDiagram
AnyObject {

}
DiagnosisConcept {

}
MedicalEvent {

}
Person {

}
Place {

}
ProcedureConcept {

}

DiagnosisConcept }o--|o CodeSystem : "in code system"
MedicalEvent }o--|o AnyObject : "metadata"
MedicalEvent }o--|o DiagnosisConcept : "diagnosis"
MedicalEvent }o--|o Place : "in location"
MedicalEvent }o--|o ProcedureConcept : "procedure"
Person ||--}o Address : "addresses"
Person ||--}o EmploymentEvent : "has employment history"
Person ||--}o FamilialRelationship : "has familial relationships"
Person ||--}o MedicalEvent : "has medical history"
Person }o--|o BirthEvent : "has birth event"
ProcedureConcept }o--|o CodeSystem : "in code system"
style MedicalEvent fill:#fde68a,stroke:#b45309,stroke-width:3px
```

#### Attributes

| Name | Cardinality: | Type | Description |
| --- | --- | --- | --- |
| **[diagnosis](#slot-diagnosis)** | <sub>0..1</sub> | [DiagnosisConcept](#diagnosisconcept) |  |
| **[in location](#slot-in location)** | <sub>0..1</sub> | [Place](#place) |  |
| **[procedure](#slot-procedure)** | <sub>0..1</sub> | [ProcedureConcept](#procedureconcept) |  |
| **Inherited from:&nbsp;[Event](#event)** |  |  |  |
| **[ended at time](#slot-ended at time)** | <sub>0..1</sub> | date |  |
| **[is current](#slot-is current)** | <sub>0..1</sub> | boolean |  |
| **[metadata](#slot-metadata)** | <sub>0..1</sub> | [AnyObject](#anyobject) | Example of a slot that has an unconstrained range |
| **[started at time](#slot-started at time)** | <sub>0..1</sub> | date |  |

#### Parents

 * [Event](#event)

#### Referenced by:

 *  **[Person](#person)** : has medical history  <sub>0..\*</sub> 




### Place



```mermaid
erDiagram
BirthEvent {

}
MedicalEvent {

}
Place {

}
WithLocation {

}

BirthEvent }o--|o AnyObject : "metadata"
BirthEvent }o--|o Place : "in location"
MedicalEvent }o--|o AnyObject : "metadata"
MedicalEvent }o--|o DiagnosisConcept : "diagnosis"
MedicalEvent }o--|o Place : "in location"
MedicalEvent }o--|o ProcedureConcept : "procedure"
WithLocation }o--|o Place : "in location"
style Place fill:#fde68a,stroke:#b45309,stroke-width:3px
```

#### Attributes

| Name | Cardinality: | Type | Description |
| --- | --- | --- | --- |
| **[id](#slot-id)** | <sub>1..1</sub> | string |  |
| **[name](#slot-name)** | <sub>0..1</sub> | string |  |
| **Mixin:&nbsp;[HasAliases](#hasaliases)** |  |  |  |
| **[aliases](#slot-hasaliases__aliases)** | <sub>0..\*</sub> | string |  |

#### Uses

 *  mixin: [HasAliases](#hasaliases)

#### Referenced by:

 *  **[BirthEvent](#birthevent)** : in location  <sub>0..1</sub> 
 *  **[MedicalEvent](#medicalevent)** : in location  <sub>0..1</sub> 
 *  **[WithLocation](#withlocation)** : in location  <sub>0..1</sub> 




### ProcedureConcept



```mermaid
erDiagram
CodeSystem {

}
MedicalEvent {

}
ProcedureConcept {

}

MedicalEvent }o--|o AnyObject : "metadata"
MedicalEvent }o--|o DiagnosisConcept : "diagnosis"
MedicalEvent }o--|o Place : "in location"
MedicalEvent }o--|o ProcedureConcept : "procedure"
ProcedureConcept }o--|o CodeSystem : "in code system"
style ProcedureConcept fill:#fde68a,stroke:#b45309,stroke-width:3px
```

#### Attributes

| Name | Cardinality: | Type | Description |
| --- | --- | --- | --- |
| **Inherited from:&nbsp;[Concept](#concept)** |  |  |  |
| **[id](#slot-id)** | <sub>1..1</sub> | string |  |
| **[name](#slot-name)** | <sub>0..1</sub> | string |  |
| **[in code system](#slot-in code system)** | <sub>0..1</sub> | [CodeSystem](#codesystem) |  |

#### Parents

 * [Concept](#concept)

#### Referenced by:

 *  **[MedicalEvent](#medicalevent)** : procedure  <sub>0..1</sub> 




### Relationship




#### Local class diagram

```mermaid
classDiagram
Relationship <|-- FamilialRelationship
style Relationship fill:#fde68a,stroke:#b45309,stroke-width:3px
```

#### Attributes

| Name | Cardinality: | Type | Description |
| --- | --- | --- | --- |
| **[cordialness](#slot-relationship_cordialness)** | <sub>0..1</sub> | [CordialnessEnum](#cordialnessenum) |  |
| **[ended at time](#slot-ended at time)** | <sub>0..1</sub> | date |  |
| **[related to](#slot-related to)** | <sub>0..1</sub> | string |  |
| **[started at time](#slot-started at time)** | <sub>0..1</sub> | date |  |
| **[type](#slot-type)** | <sub>0..1</sub> | string |  |

#### Children

 * [FamilialRelationship](#familialrelationship)




### SubSubClass2



```mermaid
erDiagram
ClassWithSpaces {

}
SubSubClass2 {

}

SubSubClass2 }o--|o ClassWithSpaces : "slot with space 2"
style Sub sub class 2 fill:#fde68a,stroke:#b45309,stroke-width:3px
```

#### Attributes

| Name | Cardinality: | Type | Description |
| --- | --- | --- | --- |
| **Inherited from:&nbsp;[SubclassTest](#subclasstest)** |  |  |  |
| **[slot with space 2](#slot-subclasstest__slot_with_space_2)** | <sub>0..1</sub> | [ClassWithSpaces](#classwithspaces) |  |
| **Inherited from:&nbsp;[ClassWithSpaces](#classwithspaces)** |  |  |  |
| **[slot with space 1](#slot-classwithspaces__slot_with_space_1)** | <sub>0..1</sub> | string |  |

#### Parents

 * [SubclassTest](#subclasstest)
     * [ClassWithSpaces](#classwithspaces)




### Activity

a provence-generating activity

```mermaid
erDiagram
Activity {

}
Agent {

}
Dataset {

}

Activity }o--|o Activity : "was informed by"
Activity }o--|o Agent : "was associated with"
Agent }o--|o Activity : "was informed by"
Agent }o--|o Agent : "acted on behalf of"
Dataset ||--}o Activity : "activities"
Dataset ||--}o CodeSystem : "code systems"
Dataset ||--}o Company : "companies"
Dataset ||--}o Person : "persons"
Dataset }o--|o AnyObject : "metadata"
style activity fill:#fde68a,stroke:#b45309,stroke-width:3px
```

#### Attributes

| Name | Cardinality: | Type | Description |
| --- | --- | --- | --- |
| **[id](#slot-id)** | <sub>1..1</sub> | string |  |
| **[description](#slot-description)** | <sub>0..1</sub> | string |  |
| **[ended at time](#slot-ended at time)** | <sub>0..1</sub> | date |  |
| **[started at time](#slot-started at time)** | <sub>0..1</sub> | date |  |
| **[used](#slot-used)** | <sub>0..1</sub> | string |  |
| **[was associated with](#slot-was associated with)** | <sub>0..1</sub> | [Agent](#agent) |  |
| **[was informed by](#slot-was informed by)** | <sub>0..1</sub> | [Activity](#activity) |  |

#### Referenced by:

 *  **[Dataset](#dataset)** : dataset__activities  <sub>0..\*</sub> 
 *  **[Activity](#activity)** : was informed by  <sub>0..1</sub> 
 *  **[Agent](#agent)** : was informed by  <sub>0..1</sub> 




### Agent

a provence-generating agent

```mermaid
erDiagram
Activity {

}
Agent {

}

Activity }o--|o Activity : "was informed by"
Activity }o--|o Agent : "was associated with"
Agent }o--|o Activity : "was informed by"
Agent }o--|o Agent : "acted on behalf of"
style agent fill:#fde68a,stroke:#b45309,stroke-width:3px
```

#### Attributes

| Name | Cardinality: | Type | Description |
| --- | --- | --- | --- |
| **[id](#slot-id)** | <sub>1..1</sub> | string |  |
| **[acted on behalf of](#slot-acted on behalf of)** | <sub>0..1</sub> | [Agent](#agent) |  |
| **[was informed by](#slot-was informed by)** | <sub>0..1</sub> | [Activity](#activity) |  |

#### Referenced by:

 *  **[Agent](#agent)** : acted on behalf of  <sub>0..1</sub> 
 *  **[Activity](#activity)** : was associated with  <sub>0..1</sub> 




### ClassWithSpaces



```mermaid
erDiagram
ClassWithSpaces {

}
SubclassTest {

}

SubclassTest }o--|o ClassWithSpaces : "slot with space 2"
style class with spaces fill:#fde68a,stroke:#b45309,stroke-width:3px
```

#### Attributes

| Name | Cardinality: | Type | Description |
| --- | --- | --- | --- |
| **[slot with space 1](#slot-classwithspaces__slot_with_space_1)** | <sub>0..1</sub> | string |  |

#### Children

 * [SubclassTest](#subclasstest)

#### Referenced by:

 *  **[SubclassTest](#subclasstest)** : subclassTest__slot_with_space_2  <sub>0..1</sub> 




### SubclassTest



```mermaid
erDiagram
ClassWithSpaces {

}
SubclassTest {

}

SubclassTest }o--|o ClassWithSpaces : "slot with space 2"
style subclass test fill:#fde68a,stroke:#b45309,stroke-width:3px
```

#### Attributes

| Name | Cardinality: | Type | Description |
| --- | --- | --- | --- |
| **[slot with space 2](#slot-subclasstest__slot_with_space_2)** | <sub>0..1</sub> | [ClassWithSpaces](#classwithspaces) |  |
| **Inherited from:&nbsp;[ClassWithSpaces](#classwithspaces)** |  |  |  |
| **[slot with space 1](#slot-classwithspaces__slot_with_space_1)** | <sub>0..1</sub> | string |  |

#### Parents

 * [ClassWithSpaces](#classwithspaces)

#### Children

 * [SubSubClass2](#subsubclass2)
 * [TubSubClass1](#tubsubclass1) - Same depth as Sub sub class 1




### TubSubClass1

Same depth as Sub sub class 1

```mermaid
erDiagram
ClassWithSpaces {

}
TubSubClass1 {

}

TubSubClass1 }o--|o ClassWithSpaces : "slot with space 2"
style tub sub class 1 fill:#fde68a,stroke:#b45309,stroke-width:3px
```

#### Attributes

| Name | Cardinality: | Type | Description |
| --- | --- | --- | --- |
| **Inherited from:&nbsp;[SubclassTest](#subclasstest)** |  |  |  |
| **[slot with space 2](#slot-subclasstest__slot_with_space_2)** | <sub>0..1</sub> | [ClassWithSpaces](#classwithspaces) |  |
| **Inherited from:&nbsp;[ClassWithSpaces](#classwithspaces)** |  |  |  |
| **[slot with space 1](#slot-classwithspaces__slot_with_space_1)** | <sub>0..1</sub> | string |  |

#### Parents

 * [SubclassTest](#subclasstest)
     * [ClassWithSpaces](#classwithspaces)




## Mixins


### HasAliases




#### Attributes

| Name | Cardinality: | Type | Description |
| --- | --- | --- | --- |
| **[aliases](#slot-hasaliases__aliases)** | <sub>0..\*</sub> | string |  |

#### Used as mixin by

 * [Organization](#organization) - An organization.
 * [Person](#person) - A person, living or dead
 * [Place](#place)

### WithLocation



```mermaid
erDiagram
Place {

}
WithLocation {

}

WithLocation }o--|o Place : "in location"
style WithLocation fill:#fde68a,stroke:#b45309,stroke-width:3px
```

#### Attributes

| Name | Cardinality: | Type | Description |
| --- | --- | --- | --- |
| **[in location](#slot-in location)** | <sub>0..1</sub> | [Place](#place) |  |

#### Used as mixin by

 * [MarriageEvent](#marriageevent)

## Slots

| Name | Cardinality/Range | Used By |
| --- | --- | --- |
| <a id="slot-id"></a>**id** | <sub>1..1</sub><br/>string | [CodeSystem](#codesystem), [Company](#company), [Concept](#concept), [DiagnosisConcept](#diagnosisconcept), [Organization](#organization), [Person](#person), [Place](#place), [ProcedureConcept](#procedureconcept), [Activity](#activity), [Agent](#agent) |
| <a id="slot-person_name"></a><a id="slot-name"></a>**name** | <sub>0..1</sub><br/>string | [CodeSystem](#codesystem), [Company](#company), [Concept](#concept), [DiagnosisConcept](#diagnosisconcept), [Friend](#friend), [Organization](#organization), [Person](#person), [Place](#place), [ProcedureConcept](#procedureconcept) |
| <a id="slot-description"></a>**description** | <sub>0..1</sub><br/>string | [Activity](#activity) |
| <a id="slot-has medical history"></a>**has medical history** | <sub>0..\*</sub><br/>[MedicalEvent](#medicalevent) | [Person](#person) |
| <a id="slot-has employment history"></a>**has employment history** | <sub>0..\*</sub><br/>[EmploymentEvent](#employmentevent) | [Person](#person) |
| <a id="slot-acted on behalf of"></a>**acted on behalf of** | <sub>0..1</sub><br/>[Agent](#agent) | [Agent](#agent) |
| <a id="slot-dataset__activities"></a>**activities** | <sub>0..\*</sub><br/>[Activity](#activity) | [Dataset](#dataset) |
| <a id="slot-activity set"></a>**activity set** | <sub>0..\*</sub><br/>[Activity](#activity) |  |
| <a id="slot-addresses"></a>**addresses** | <sub>0..\*</sub><br/>[Address](#address) | [Person](#person) |
| <a id="slot-age in years"></a>**age in years**<br/>number of years since birth | <sub>0..1</sub><br/>integer | [Person](#person) |
| <a id="slot-agent set"></a>**agent set** | <sub>0..\*</sub><br/>[Agent](#agent) |  |
| <a id="slot-hasaliases__aliases"></a>**aliases** | <sub>0..\*</sub><br/>string | [Company](#company), [HasAliases](#hasaliases), [Organization](#organization), [Person](#person), [Place](#place) |
| <a id="slot-altitude"></a>**altitude** | <sub>0..1</sub><br/>decimal | [Address](#address) |
| <a id="slot-anyofsimpletype__attribute1"></a>**attribute1** | <sub>0..1</sub><br/>string | [AnyOfSimpleType](#anyofsimpletype) |
| <a id="slot-anyofclasses__attribute2"></a>**attribute2** | <sub>0..1</sub><br/>string | [AnyOfClasses](#anyofclasses) |
| <a id="slot-anyofenums__attribute3"></a>**attribute3** | <sub>0..1</sub><br/>string | [AnyOfEnums](#anyofenums) |
| <a id="slot-anyofmix__attribute4"></a>**attribute4** | <sub>0..1</sub><br/>string | [AnyOfMix](#anyofmix) |
| <a id="slot-equalsstring__attribute5"></a>**attribute5** | <sub>0..1</sub><br/>string | [EqualsString](#equalsstring) |
| <a id="slot-equalsstringin__attribute6"></a>**attribute6** | <sub>0..1</sub><br/>string | [EqualsStringIn](#equalsstringin) |
| <a id="slot-company__ceo"></a>**ceo** | <sub>0..1</sub><br/>[Person](#person) | [Company](#company) |
| <a id="slot-city"></a>**city** | <sub>0..1</sub><br/>string | [Address](#address) |
| <a id="slot-dataset__code_systems"></a>**code systems** | <sub>0..\*</sub><br/>[CodeSystem](#codesystem) | [Dataset](#dataset) |
| <a id="slot-dataset__companies"></a>**companies** | <sub>0..\*</sub><br/>[Company](#company) | [Dataset](#dataset) |
| <a id="slot-familialrelationship_cordialness"></a><a id="slot-relationship_cordialness"></a>**cordialness** | <sub>0..1</sub><br/>[CordialnessEnum](#cordialnessenum) | [FamilialRelationship](#familialrelationship), [Relationship](#relationship) |
| <a id="slot-diagnosis"></a>**diagnosis** | <sub>0..1</sub><br/>[DiagnosisConcept](#diagnosisconcept) | [MedicalEvent](#medicalevent) |
| <a id="slot-employed at"></a>**employed at** | <sub>0..1</sub><br/>[Company](#company) | [EmploymentEvent](#employmentevent) |
| <a id="slot-ended at time"></a>**ended at time** | <sub>0..1</sub><br/>date | [BirthEvent](#birthevent), [EmploymentEvent](#employmentevent), [Event](#event), [FamilialRelationship](#familialrelationship), [MarriageEvent](#marriageevent), [MedicalEvent](#medicalevent), [Relationship](#relationship), [Activity](#activity) |
| <a id="slot-has birth event"></a>**has birth event** | <sub>0..1</sub><br/>[BirthEvent](#birthevent) | [Person](#person) |
| <a id="slot-has familial relationships"></a>**has familial relationships** | <sub>0..\*</sub><br/>[FamilialRelationship](#familialrelationship) | [Person](#person) |
| <a id="slot-has marriage history"></a>**has marriage history** | <sub>0..\*</sub><br/>[MarriageEvent](#marriageevent) |  |
| <a id="slot-in code system"></a>**in code system** | <sub>0..1</sub><br/>[CodeSystem](#codesystem) | [Concept](#concept), [DiagnosisConcept](#diagnosisconcept), [ProcedureConcept](#procedureconcept) |
| <a id="slot-in location"></a>**in location** | <sub>0..1</sub><br/>[Place](#place) | [BirthEvent](#birthevent), [MarriageEvent](#marriageevent), [MedicalEvent](#medicalevent), [WithLocation](#withlocation) |
| <a id="slot-is current"></a>**is current** | <sub>0..1</sub><br/>boolean | [BirthEvent](#birthevent), [EmploymentEvent](#employmentevent), [Event](#event), [MarriageEvent](#marriageevent), [MedicalEvent](#medicalevent) |
| <a id="slot-person__is_living"></a>**is_living** | <sub>0..1</sub><br/>[LifeStatusEnum](#lifestatusenum) | [Person](#person) |
| <a id="slot-life_status"></a>**life_status** | <sub>0..1</sub><br/>[LifeStatusEnum](#lifestatusenum) |  |
| <a id="slot-long_id"></a>**long_id** | <sub>0..1</sub><br/>[LongEnum](#longenum) | [CodeSystem](#codesystem) |
| <a id="slot-married to"></a>**married to** | <sub>0..1</sub><br/>[Person](#person) | [MarriageEvent](#marriageevent) |
| <a id="slot-metadata"></a>**metadata**<br/>Example of a slot that has an unconstrained range | <sub>0..1</sub><br/>[AnyObject](#anyobject) | [BirthEvent](#birthevent), [Dataset](#dataset), [EmploymentEvent](#employmentevent), [Event](#event), [MarriageEvent](#marriageevent), [MedicalEvent](#medicalevent) |
| <a id="slot-mixin_slot_i"></a>**mixin_slot_I** | <sub>0..1</sub><br/>string |  |
| <a id="slot-dataset__persons"></a>**persons** | <sub>0..\*</sub><br/>[Person](#person) | [Dataset](#dataset) |
| <a id="slot-procedure"></a>**procedure** | <sub>0..1</sub><br/>[ProcedureConcept](#procedureconcept) | [MedicalEvent](#medicalevent) |
| <a id="slot-familialrelationship_related to"></a>**related to** | <sub>1..1</sub><br/>[Person](#person) | [FamilialRelationship](#familialrelationship) |
| <a id="slot-related to"></a>**related to** | <sub>0..1</sub><br/>string | [Relationship](#relationship) |
| <a id="slot-classwithspaces__slot_with_space_1"></a>**slot with space 1** | <sub>0..1</sub><br/>string | [SubSubClass2](#subsubclass2), [ClassWithSpaces](#classwithspaces), [SubclassTest](#subclasstest), [TubSubClass1](#tubsubclass1) |
| <a id="slot-subclasstest__slot_with_space_2"></a>**slot with space 2** | <sub>0..1</sub><br/>[ClassWithSpaces](#classwithspaces) | [SubSubClass2](#subsubclass2), [SubclassTest](#subclasstest), [TubSubClass1](#tubsubclass1) |
| <a id="slot-person_species name"></a>**species name** | <sub>0..1</sub><br/>string | [Person](#person) |
| <a id="slot-started at time"></a>**started at time** | <sub>0..1</sub><br/>date | [BirthEvent](#birthevent), [EmploymentEvent](#employmentevent), [Event](#event), [FamilialRelationship](#familialrelationship), [MarriageEvent](#marriageevent), [MedicalEvent](#medicalevent), [Relationship](#relationship), [Activity](#activity) |
| <a id="slot-person_stomach count"></a>**stomach count** | <sub>0..1</sub><br/>integer | [Person](#person) |
| <a id="slot-street"></a>**street** | <sub>0..1</sub><br/>string | [Address](#address) |
| <a id="slot-fakeclass__test_attribute"></a>**test_attribute** | <sub>0..1</sub><br/>string | [FakeClass](#fakeclass) |
| <a id="slot-tree_slot_a"></a>**tree_slot_A** | <sub>0..1</sub><br/>string |  |
| <a id="slot-tree_slot_b"></a>**tree_slot_B** | <sub>0..1</sub><br/>string |  |
| <a id="slot-tree_slot_c"></a>**tree_slot_C** | <sub>0..1</sub><br/>string |  |
| <a id="slot-employmentevent_type"></a><a id="slot-type"></a>**type** | <sub>0..1</sub><br/>string | [EmploymentEvent](#employmentevent), [Relationship](#relationship) |
| <a id="slot-familialrelationship_type"></a>**type** | <sub>1..1</sub><br/>[FamilialRelationshipType](#familialrelationshiptype) | [FamilialRelationship](#familialrelationship) |
| <a id="slot-used"></a>**used** | <sub>0..1</sub><br/>string | [Activity](#activity) |
| <a id="slot-was associated with"></a>**was associated with** | <sub>0..1</sub><br/>[Agent](#agent) | [Activity](#activity) |
| <a id="slot-was generated by"></a>**was generated by** | <sub>0..1</sub><br/>[Activity](#activity) |  |
| <a id="slot-was informed by"></a>**was informed by** | <sub>0..1</sub><br/>[Activity](#activity) | [Activity](#activity), [Agent](#agent) |

## Enums


### CordialnessEnum



| Text | Meaning: | Description |
| --- | --- | --- |
| hateful | None | spiteful |
| heartfelt | None | warm and hearty friendliness |
| indifferent | None | not overly friendly nor obnoxiously spiteful |

#### Used by

 *  **[FamilialRelationship](#familialrelationship)** *[FamilialRelationship_cordialness](#slot-familialrelationship_cordialness)*  <sub>0..1</sub> 
 *  **[Relationship](#relationship)** *[Relationship_cordialness](#slot-relationship_cordialness)*  <sub>0..1</sub> 

### DiagnosisType



| Text | Meaning: | Description |
| --- | --- | --- |
| TODO | None |  |

### EmploymentEventType

codes for different kinds of employment/HR related events

| Text | Meaning: | Description |
| --- | --- | --- |
| FIRE | bizcodes:002 |  |
| HIRE | bizcodes:001 | event for a new employee |
| PROMOTION | bizcodes:003 | promotion event |
| TRANSFER | bizcodes:004 | transfer internally |

### FamilialRelationshipType



| Text | Meaning: | Description |
| --- | --- | --- |
| CHILD_OF | None |  |
| PARENT_OF | None |  |
| SIBLING_OF | None |  |

#### Used by

 *  **[FamilialRelationship](#familialrelationship)** *[FamilialRelationship_type](#slot-familialrelationship_type)*  <sub>1..1</sub> 

### KitchenStatus



| Text | Meaning: | Description |
| --- | --- | --- |
| CLEAN | None |  |
| DIRTY | None |  |

### LifeStatusEnum



| Text | Meaning: | Description |
| --- | --- | --- |
| DEAD | None |  |
| LIVING | None |  |
| UNKNOWN | None |  |

#### Used by

 *  **[Person](#person)** *[person__is_living](#slot-person__is_living)*  <sub>0..1</sub> 

### LongEnum

An example enum whose joined values will exceed 255 characters.

| Text | Meaning: | Description |
| --- | --- | --- |
| AlphaSequenceIdentifier01_LongPatternLongPatternLongPattern | None |  |
| BetaSequenceIdentifier02_LongPatternLongPatternLongPattern | None |  |
| DeltaSequenceIdentifier04_LongPatternLongPatternLongPattern | None |  |
| EpsilonSequenceIdentifier05_LongPatternLongPatternLongPattern | None |  |
| EtaSequenceIdentifier07_LongPatternLongPatternLongPattern | None |  |
| GammaSequenceIdentifier03_LongPatternLongPatternLongPattern | None |  |
| IotaSequenceIdentifier09_LongPatternLongPatternLongPattern | None |  |
| KappaSequenceIdentifier10_LongPatternLongPatternLongPattern | None |  |
| LambdaSequenceIdentifier11_LongPatternLongPatternLongPattern | None |  |
| MuSequenceIdentifier12_LongPatternLongPatternLongPattern | None |  |
| NuSequenceIdentifier13_LongPatternLongPatternLongPattern | None |  |
| OmicronSequenceIdentifier15_LongPatternLongPatternLongPattern | None |  |
| PiSequenceIdentifier16_LongPatternLongPatternLongPattern | None |  |
| RhoSequenceIdentifier17_LongPatternLongPatternLongPattern | None |  |
| ThetaSequenceIdentifier08_LongPatternLongPatternLongPattern | None |  |
| XiSequenceIdentifier14_LongPatternLongPatternLongPattern | None |  |
| ZetaSequenceIdentifier06_LongPatternLongPatternLongPattern | None |  |

#### Used by

 *  **[CodeSystem](#codesystem)** *[long_id](#slot-long_id)*  <sub>0..1</sub> 

### OtherCodes



| Text | Meaning: | Description |
| --- | --- | --- |
| a b | None |  |
