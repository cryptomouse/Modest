target datalayout = "e-m:o-i64:64-i128:128-n32:64-S128"
target triple = "arm64-apple-macosx27.0.0"

%Unit = type i1
%Bool = type i1
%Byte = type i8
%Word8 = type i8
%Word16 = type i16
%Word32 = type i32
%Word64 = type i64
%Word128 = type i128
%Char8 = type i8
%Char16 = type i16
%Char32 = type i32
%Int8 = type i8
%Int16 = type i16
%Int32 = type i32
%Int64 = type i64
%Int128 = type i128
%Nat8 = type i8
%Nat16 = type i16
%Nat32 = type i32
%Nat64 = type i64
%Nat128 = type i128
%Float16 = type half
%Float32 = type float
%Float64 = type double
%Fixed32 = type i32
%Fixed64 = type i64
%Size = type i64
%Str8 = type [0 x %Char8]
%Str16 = type [0 x %Char16]
%Str32 = type [0 x %Char32]
%__VA_List = type ptr

declare void @llvm.memcpy.p0.p0.i32(ptr, ptr, i32, i1)
declare void @llvm.memmove.p0.p0.i32(ptr, ptr, i32, i1)
declare void @llvm.memset.p0.i32(ptr, i8, i32, i1)
declare ptr @llvm.stacksave()
declare void @llvm.stackrestore(ptr)

; MODULE: queueWord8

; -- print includes --
; -- end print includes --
; -- print imports 'queueWord8' --

; from import "builtin"

; end from import "builtin"

; from import "queue"
%queue_Queue = type {
	%Nat32,
	%Nat32,
	%Nat32,
	%Nat32
}

declare %Bool @queue_init(ptr %q, %Nat32 %capacity)
declare void @queue_deinit(ptr %q)
declare void @queue_clear(ptr %q)
declare %Nat32 @queue_capacity(ptr %q)
declare %Nat32 @queue_size(ptr %q)
declare %Bool @queue_isEmpty(ptr %q)
declare %Bool @queue_isFull(ptr %q)
declare %Nat32 @queue_getPutPosition(ptr %q)
declare %Nat32 @queue_getGetPosition(ptr %q)

; end from import "queue"
; -- end print imports 'queueWord8' --
; -- strings --
; -- endstrings --
%queueWord8_QueueWord8 = type {
	%queue_Queue,
	ptr
}

define %Bool @queueWord8_init(ptr %q, ptr %buf, %Nat32 %capacity) {
; if_0
	%1 = icmp eq ptr %buf, null
	%2 = icmp eq %Nat32 %capacity, 0
	%3 = or %Bool %1, %2
	br %Bool %3, label %then_0, label %endif_0
then_0:
	ret %Bool 0
4:
	br label %endif_0
endif_0:
	%5 = getelementptr %queueWord8_QueueWord8, ptr %q, %Int32 0, %Int32 1
	store ptr %buf, ptr %5
	%6 = getelementptr %queueWord8_QueueWord8, ptr %q, %Int32 0, %Int32 0
	%7 = call %Bool @queue_init(ptr %6, %Nat32 %capacity)
	ret %Bool %7
}

define void @queueWord8_deinit(ptr %q) {
	%1 = getelementptr %queueWord8_QueueWord8, ptr %q, %Int32 0, %Int32 0
	%2 = call %Nat32 @queue_capacity(ptr %1)
	%3 = zext %Nat32 %2 to %Size
	%4 = mul %Size %3, 1
	%5 = mul %Size %3, 1
	%6 = getelementptr %queueWord8_QueueWord8, ptr %q, %Int32 0, %Int32 1
	%7 = load ptr, ptr %6
	%8 = mul %Size %3, 1
	%9 = mul %Size %3, 1
	%10 = mul %Size %3, 1
	%11 = mul %Size %3, 1
	%12 = trunc %Size %11 to %Nat32
	call void (ptr, i8, i32, i1) @llvm.memset.p0.i32(ptr %7, i8 0, %Nat32 %12, i1 0)
	%13 = getelementptr %queueWord8_QueueWord8, ptr %q, %Int32 0, %Int32 0
	call void @queue_deinit(ptr %13)
	%14 = getelementptr %queueWord8_QueueWord8, ptr %q, %Int32 0, %Int32 1
	store ptr null, ptr %14
	ret void
}

define %Nat32 @queueWord8_capacity(ptr %q) {
	%1 = getelementptr %queueWord8_QueueWord8, ptr %q, %Int32 0, %Int32 0
	%2 = call %Nat32 @queue_capacity(ptr %1)
	ret %Nat32 %2
}

define %Nat32 @queueWord8_size(ptr %q) {
	%1 = getelementptr %queueWord8_QueueWord8, ptr %q, %Int32 0, %Int32 0
	%2 = call %Nat32 @queue_size(ptr %1)
	ret %Nat32 %2
}

define %Bool @queueWord8_isFull(ptr %q) {
	%1 = getelementptr %queueWord8_QueueWord8, ptr %q, %Int32 0, %Int32 0
	%2 = call %Bool @queue_isFull(ptr %1)
	ret %Bool %2
}

define %Bool @queueWord8_isEmpty(ptr %q) {
	%1 = getelementptr %queueWord8_QueueWord8, ptr %q, %Int32 0, %Int32 0
	%2 = call %Bool @queue_isEmpty(ptr %1)
	ret %Bool %2
}

define %Bool @queueWord8_put(ptr %q, %Word8 %b) {
; if_0
	%1 = getelementptr %queueWord8_QueueWord8, ptr %q, %Int32 0, %Int32 0
	%2 = call %Bool @queue_isFull(ptr %1)
	br %Bool %2, label %then_0, label %endif_0
then_0:
	ret %Bool 0
3:
	br label %endif_0
endif_0:
	%4 = getelementptr %queueWord8_QueueWord8, ptr %q, %Int32 0, %Int32 0
	%5 = call %Nat32 @queue_getPutPosition(ptr %4)
	%6 = getelementptr %queueWord8_QueueWord8, ptr %q, %Int32 0, %Int32 1
	%7 = load ptr, ptr %6
	%8 = bitcast %Nat32 %5 to %Nat32
	%9 = getelementptr [0 x %Word8], ptr %7, %Int32 0, %Nat32 %8
	store %Word8 %b, ptr %9
	ret %Bool 1
}

define %Bool @queueWord8_get(ptr %q, ptr %b) {
; if_0
	%1 = getelementptr %queueWord8_QueueWord8, ptr %q, %Int32 0, %Int32 0
	%2 = call %Bool @queue_isEmpty(ptr %1)
	br %Bool %2, label %then_0, label %endif_0
then_0:
	ret %Bool 0
3:
	br label %endif_0
endif_0:
	%4 = getelementptr %queueWord8_QueueWord8, ptr %q, %Int32 0, %Int32 0
	%5 = call %Nat32 @queue_getGetPosition(ptr %4)
	%6 = getelementptr %queueWord8_QueueWord8, ptr %q, %Int32 0, %Int32 1
	%7 = load ptr, ptr %6
	%8 = bitcast %Nat32 %5 to %Nat32
	%9 = getelementptr [0 x %Word8], ptr %7, %Int32 0, %Nat32 %8
	%10 = load %Word8, ptr %9
	store %Word8 %10, ptr %b
	ret %Bool 1
}

define %Nat32 @queueWord8_read(ptr %q, ptr %data, %Nat32 %len) {
	%n = alloca %Nat32, align 4
	%x = alloca %Word8, align 1
	store %Nat32 0, ptr %n
; while_1
	br label %again_1
again_1:
	%1 = load %Nat32, ptr %n
	%2 = icmp ult %Nat32 %1, %len
	br %Bool %2, label %body_1, label %break_1
body_1:
	store %Word8 0, ptr %x
; if_0
	%3 = call %Bool @queueWord8_get(ptr %q, ptr %x)
	%4 = xor %Bool %3, 1
	br %Bool %4, label %then_0, label %endif_0
then_0:
	br label %break_1
5:
	br label %endif_0
endif_0:
	%6 = load %Nat32, ptr %n
	%7 = bitcast %Nat32 %6 to %Nat32
	%8 = getelementptr [0 x %Word8], ptr %data, %Int32 0, %Nat32 %7
	%9 = load %Word8, ptr %x
	store %Word8 %9, ptr %8
	%10 = load %Nat32, ptr %n
	%11 = add %Nat32 %10, 1
	store %Nat32 %11, ptr %n
	br label %again_1
break_1:
	%12 = load %Nat32, ptr %n
	ret %Nat32 %12
}

define %Nat32 @queueWord8_write(ptr %q, ptr %data, %Nat32 %len) {
	%n = alloca %Nat32, align 4
	store %Nat32 0, ptr %n
; while_1
	br label %again_1
again_1:
	%1 = load %Nat32, ptr %n
	%2 = icmp ult %Nat32 %1, %len
	br %Bool %2, label %body_1, label %break_1
body_1:
	%3 = load %Nat32, ptr %n
	%4 = bitcast %Nat32 %3 to %Nat32
	%5 = getelementptr [0 x %Word8], ptr %data, %Int32 0, %Nat32 %4
	%6 = load %Word8, ptr %5
; if_0
	%7 = call %Bool @queueWord8_put(ptr %q, %Word8 %6)
	%8 = xor %Bool %7, 1
	br %Bool %8, label %then_0, label %endif_0
then_0:
	br label %break_1
9:
	br label %endif_0
endif_0:
	%10 = load %Nat32, ptr %n
	%11 = add %Nat32 %10, 1
	store %Nat32 %11, ptr %n
	br label %again_1
break_1:
	%12 = load %Nat32, ptr %n
	ret %Nat32 %12
}

define void @queueWord8_clear(ptr %q) {
	%1 = getelementptr %queueWord8_QueueWord8, ptr %q, %Int32 0, %Int32 0
	%2 = call %Nat32 @queue_capacity(ptr %1)
	%3 = zext %Nat32 %2 to %Size
	%4 = mul %Size %3, 1
	%5 = mul %Size %3, 1
	%6 = getelementptr %queueWord8_QueueWord8, ptr %q, %Int32 0, %Int32 1
	%7 = load ptr, ptr %6
	%8 = mul %Size %3, 1
	%9 = mul %Size %3, 1
	%10 = mul %Size %3, 1
	%11 = mul %Size %3, 1
	%12 = trunc %Size %11 to %Nat32
	call void (ptr, i8, i32, i1) @llvm.memset.p0.i32(ptr %7, i8 0, %Nat32 %12, i1 0)
	%13 = getelementptr %queueWord8_QueueWord8, ptr %q, %Int32 0, %Int32 0
	call void @queue_clear(ptr %13)
	ret void
}
